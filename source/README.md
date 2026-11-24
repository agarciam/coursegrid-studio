# CourseGrid Studio source

## Development environment

Run commands from the repository root. Use 64-bit Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c source/packaging/runtime-constraints.txt -e ".[test]"
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1`. Dependencies are OR-Tools 9.15.6755 and openpyxl 3.1.5; runtime transitive versions are pinned in packaging/runtime-constraints.txt.

The authoritative package is source/src/coursegrid_studio. Packaging stages installed code, runtime metadata, license notices and user-guide/examples in temporary directories. Never edit generated copies. Existing build outputs and vendor inputs are preserved in source/.build-cache; new builds must use separate output paths to protect releases in distribution/.

# Test and build installers

Run the commands from the repository root. The builds use the Python package in `source/src/` and the workbooks in `user-guide/examples/`.

## Run the tests

In the Python 3.12 environment created in the [development setup](#development-environment), install the test extra and run pytest. Node.js runs the Apps Script tests locally.

```bash
python -m pip install -c source/packaging/runtime-constraints.txt '.[test]'
python -m pytest
node --test user-guide/forms/tests/intake.test.cjs
```

## Build the Linux amd64 package

On Ubuntu 24.04 x64, install the build tools and run the package script.

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv libpython3.12t64 python3-tk dpkg-dev binutils xz-utils
PYTHON=/usr/bin/python3.12 bash source/packaging/linux/build-deb.sh source/.build-cache/new-linux
```

The script creates the `.deb` and its SHA-256 checksum in `source/.build-cache/new-linux`. The **Linux amd64 Debian package** workflow in GitHub Actions builds the package and runs the bundled example through the terminal and desktop.

## Build the Windows x64 setup

On Linux, use Python 3.12 with pip, NSIS 3.11 or later with amd64 Unicode stubs, and `msiextract` from `msitools`. Place the following three vendor files in `source/.build-cache/windows/`. [CPython 3.12.10 x64 embedded ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) · [Matching Tcl/Tk component](https://www.python.org/ftp/python/3.12.10/amd64/tcltk.msi) · [Microsoft Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

```bash
python3.12 source/packaging/build_wheel.py source/.build-cache/new-windows
wheel=source/.build-cache/new-windows/coursegrid_studio-2.1.0-py3-none-any.whl
python3.12 -m pip download --only-binary=:all: --platform win_amd64 \
  --python-version 3.12 --implementation cp --abi cp312 \
  -c source/packaging/runtime-constraints.txt --dest source/.build-cache/windows/wheelhouse "$wheel"
python3.12 source/packaging/windows/build_embedded.py \
  --wheel "$wheel" --wheelhouse source/.build-cache/windows/wheelhouse \
  --python-zip source/.build-cache/windows/python-3.12.10-embed-amd64.zip \
  --tk-msi source/.build-cache/windows/tcltk.msi --vc-redist source/.build-cache/windows/vc_redist.x64.exe \
  --output source/.build-cache/new-windows/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

On a dedicated Windows x64 test machine, run the following in PowerShell with administrator access. The test installs the setup, runs the bundled workbook using the installed desktop and removes the test installation.

```powershell
.\source\packaging\windows\test-setup.ps1 -Setup .\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```


## Layout audit and local verification

The supplied tree had no Git metadata, so committed and uncommitted changes could not be distinguished. The former build/lib package matched src byte for byte. Extracted installer checks contained generated package copies; earlier Windows checks had older desktop implementations. The editable source retained the latest offline help and license support. Packaging launchers and recipes are unique source and remain under source/packaging. Historical generated copies, vendor downloads, extracted installer notices, and old binaries remain in the ignored source/.build-cache solely as build history; no build reads application code from that cache. Some historical extracted examples differ from the public synthetic examples and remain archived there.

Local checks passed: 14 Python tests (including GUI), three Node Forms tests, Excel and CSV validation, the public CLI solve (OPTIMAL, objective 0, audit passed), the five teaching reproduction cases, wheel build, Debian build using Ubuntu Python 3.12, and the extracted Debian payload CLI and desktop installer checks. Release SHA-256 checks passed before and after the moves. The Debian test used extraction rather than system installation. Windows setup compilation and native installation/uninstallation remain pending: this Linux host lacks NSIS and msiextract. The existing PowerShell installer test is preserved.
