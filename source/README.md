# CourseGrid Studio source

[Project overview](../README.md)

<a id="development-environment" name="development-environment"></a>

## Development environment

Run commands from the repository root. Use 64-bit Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c source/packaging/runtime-constraints.txt -e ".[test]"
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1`. Dependencies are OR-Tools 9.15.6755 and openpyxl 3.1.5; runtime transitive versions are pinned in packaging/runtime-constraints.txt.

The authoritative package is source/src/coursegrid_studio. Packaging stages installed code, runtime metadata, license notices and user-guide/examples in temporary directories. Never edit generated copies. Only current build inputs and vendor dependencies are retained in source/.build-cache/current.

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
PYTHON=/usr/bin/python3.12 bash source/packaging/linux/build-deb.sh distribution
```

The script creates the `.deb` and its SHA-256 checksum in distribution/ by default. Close the application, then reinstall from the repository root:

```bash
sudo apt install --reinstall ./distribution/coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

An explicit output directory can still be supplied for CI or isolated builds. The **Linux amd64 Debian package** workflow in GitHub Actions builds the package and runs the bundled example through the terminal and desktop.

## Build the Windows x64 setup

On Linux, use Python 3.12 with pip, NSIS 3.11 or later with amd64 Unicode stubs, and `msiextract` from `msitools`. Place the following three vendor files in `source/.build-cache/current/vendor/`. [CPython 3.12.10 x64 embedded ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) · [Matching Tcl/Tk component](https://www.python.org/ftp/python/3.12.10/amd64/tcltk.msi) · [Microsoft Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

```bash
python3.12 source/packaging/build_wheel.py source/.build-cache/current/windows
wheel=source/.build-cache/current/windows/coursegrid_studio-2.1.0-py3-none-any.whl
python3.12 -m pip download --only-binary=:all: --platform win_amd64 \
  --python-version 3.12 --implementation cp --abi cp312 \
  -c source/packaging/runtime-constraints.txt --dest source/.build-cache/current/vendor/wheelhouse "$wheel"
python3.12 source/packaging/windows/build_embedded.py \
  --wheel "$wheel" --wheelhouse source/.build-cache/current/vendor/wheelhouse \
  --python-zip source/.build-cache/current/vendor/python-3.12.10-embed-amd64.zip \
  --tk-msi source/.build-cache/current/vendor/tcltk.msi --vc-redist source/.build-cache/current/vendor/vc_redist.x64.exe \
  --output distribution/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

On a dedicated Windows x64 test machine, run the following in PowerShell with administrator access. The test installs the setup, runs the bundled workbook using the installed desktop and removes the test installation.

```powershell
.\source\packaging\windows\test-setup.ps1 -Setup .\distribution\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```


<a id="regression-experiments-and-coverage" name="regression-experiments-and-coverage"></a>

## Regression experiments and coverage

The [user guide catalog](../user-guide/README.md#complete-example-and-template-catalog) describes all distributed examples and templates. The [experiment README](../experiments/README.md) documents teaching-only, one-seed, full-factorial, longer-limit, and standalone paired comparisons. The following regression variants are constructed in tests rather than distributed as additional workbooks:

| Test / variant | Purpose and expected evidence |
| --- | --- |
| Five teaching cases | Assert statuses, costs, idle counts, audit, and output presence for examples 01–05. |
| Two interchangeable INTRO sessions | Compare grouped and labelled models on a modified 01 input: both OPTIMAL, objective 2; grouped has half as many placement variables. Both audits pass and session labels 1 and 2 are exported. Deliberately corrupting the reported objective is rejected by the audit. |
| Spanish CSV | Spanish table/column names and decimal instructor reference 001.0 resolve to roster ID 001; a period-1 block forces period 2, with time cost 4. Reusing the destination fails. |
| Shared minimal template | CLI generates one six-core-sheet template. The documented trial solves with fixed staffing before Forms capture (objective 5) and after rank-1 review (objective 0), including open staffing and both encodings. Both audits pass; blank catalogs are rejected. |
| Reviewed-input revisions | An obsolete availability response ID fails validation; removing the fixed-staffing no-response exception fails; an explicitly reviewed duplicate-subject exception is accepted and recorded. |
| Fixed meeting over a clock break | Modify the resource example so a duration-two fixed lab crosses the clock break; expect INFEASIBLE and a diagnostic mentioning clock breaks. |
| Pre-cancelled model build | A cancellation event set before solving produces CANCELLED, a summary, and no timetable. This tests reporting rather than performance. |
| Decimal reference with active/inactive roster | Reference 723.0 resolves to 723 when active; an inactive instructor remains ineligible. |
| CLI explicit and compact syntax | `solve` and option-only invocations honor English flags, seed, both encodings, and first-incumbent mode; reject Spanish interface aliases while accepting bilingual input; assert an audited optimum and canonical manifest mode solve. Help advertises solve. |
| Desktop interaction | Operate actual Tk controls for offline help, About/license, loading a supplied example, Validate, and Solve, and check timetable output. Requires a graphical display; the test skips when Tk cannot open one. |
| Apps Script simulation | Node tests cover automatic creation of missing review sheets, empty-sheet initialization, preservation of populated/manual rows, invalid-header rejection, English/Spanish setup, and synchronization/review revisions and deletion handling using simulated services. They do not authorize live Google accounts. |

Execute `python -m pytest` and `node --test user-guide/forms/tests/intake.test.cjs` from the root. These are functional regression checks, not published timing measurements. The installer checks use the bundled 01 workbook and actual desktop controls to require OPTIMAL, objective 0, audit passed, HTML export, working help/license resources, visible objective/audit details, Clear behavior, and absence of Save examples. Linux CI also validates and solves that workbook through the installed CLI. Windows test-setup.ps1 installs, exercises, and uninstalls its test installation on a dedicated Windows host. None of these installer checks runs the full factorial benchmark.


## Release 2.1.0

The first release uses application version 2.1.0 for the Python package, Linux installer, Windows installer, and citation. Both installers are built from the same source. See the [release details](../distribution/README.md#release-210) for features and downloads.

Deliverables are stored in distribution/ with matching SHA256SUMS. Synthetic example generation is available through the CLI examples command. The desktop provides Validate, Diagnose, Solve, Cancel, Open result, and Clear, with detailed result reporting. The [user guide](../user-guide/README.md) describes the interface and input formats.

Validation includes Python regression tests with actual Tk interaction, nine Forms tests, a CLI solve, the teaching reproduction check, the Linux package GUI check, and comparison of the Windows payload source and examples with the repository. Native Windows installation/uninstallation must be checked with test-setup.ps1; payload inspection on Linux does not replace this platform test.

## Deploy the English-only interface (2.1.0)

These are manual deployment instructions, not steps performed by the tests. Keep the application version and installer names at 2.1.0. English CLI commands accept bilingual spreadsheet/questionnaire data. No GUI controls, solver code, input normalization, Forms scripts, or datasets need replacement independently of the application package.

### Python installation

An existing editable installation already imports the changed source: restart any running CLI/GUI process. No editable reinstall is required. For a non-editable Python installation, reinstall in its active Python 3.12 environment from the repository root:

```bash
python -m pip install --force-reinstall --no-deps .
```

Dependencies have not changed. Uninstalling the Python package first is unnecessary.

### Build both installers into a separate staging directory

Installer users require rebuilt packages because installed executables contain copies of the Python code. Both platforms need rebuilding even though the GUI labels themselves are unchanged: the Linux launcher and Windows runtime also expose the CLI. Existing distribution/ assets must remain untouched until the staged builds have been tested.

From the repository root, using the build prerequisites described above:

```bash
mkdir -p source/.build-cache/english-interface/linux source/.build-cache/english-interface/windows
PYTHON=/usr/bin/python3.12 bash source/packaging/linux/build-deb.sh source/.build-cache/english-interface/linux
.venv/bin/python source/packaging/build_wheel.py source/.build-cache/english-interface/windows
.venv/bin/python -m pip download --only-binary=:all: --platform win_amd64 \
  --python-version 3.12 --implementation cp --abi cp312 \
  -c source/packaging/runtime-constraints.txt \
  --dest source/.build-cache/english-interface/windows/wheelhouse \
  source/.build-cache/english-interface/windows/coursegrid_studio-2.1.0-py3-none-any.whl
```

This working tree retains locally extracted NSIS and msitools under source/.build-cache/current/tools, and vendor runtime files under source/.build-cache/current/vendor. With those tools, build Windows from Linux as follows. A fresh checkout must obtain these prerequisites as described above.

```bash
NSISDIR="$PWD/source/.build-cache/current/tools/usr/share/nsis" \
LD_LIBRARY_PATH="$PWD/source/.build-cache/current/tools/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
.venv/bin/python source/packaging/windows/build_embedded.py \
  --wheel source/.build-cache/english-interface/windows/coursegrid_studio-2.1.0-py3-none-any.whl \
  --wheelhouse source/.build-cache/english-interface/windows/wheelhouse \
  --python-zip source/.build-cache/current/vendor/python-3.12.10-embed-amd64.zip \
  --tk-msi source/.build-cache/current/vendor/tcltk.msi \
  --vc-redist source/.build-cache/current/vendor/vc_redist.x64.exe \
  --makensis "$PWD/source/.build-cache/current/tools/usr/bin/makensis" \
  --msiextract "$PWD/source/.build-cache/current/tools/usr/bin/msiextract" \
  --output source/.build-cache/english-interface/windows/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

Close the existing desktop before testing installation. Linux can reinstall the staged package directly; no uninstall is needed:

```bash
sudo apt install --reinstall ./source/.build-cache/english-interface/linux/coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio --version
coursegrid-studio solve --help
coursegrid-studio validate --input /usr/share/coursegrid-studio/examples/01-start.xlsx
coursegrid-studio-gui --installer-check /usr/share/coursegrid-studio/examples/01-start.xlsx /tmp/coursegrid-english-interface-install-check
```

Use a fresh destination for installer-check. Also check removed aliases manually against the installed CLI or rerun the CLI rejection tests in the installed environment. On a dedicated Windows machine, test the setup with administrator PowerShell:

```powershell
.\source\packaging\windows\test-setup.ps1 -Setup .\source\.build-cache\english-interface\windows\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

That smoke test installs and removes its test installation. A normal user can execute the setup to reinstall directly without a separate uninstall. Native Windows verification remains necessary; Linux cross-building is insufficient.

### Build without creating or modifying an environment

The standard Linux recipe creates a temporary build venv, and a standard wheel build uses pip build isolation. If environment creation is prohibited, use the existing project interpreter with build tools unpacked into the ignored staging directory. This does not install the application or build dependencies into that interpreter, Anaconda, or the system. It requires the existing project runtime dependencies to be available. The optional COURSEGRID_BUILD_PYTHON path skips both venv creation and pip installation; PYTHONPATH must supply PyInstaller and the staged application metadata.

```bash
mkdir -p source/.build-cache/english-interface/build-tools/wheels
.venv/bin/python -m pip download --only-binary=:all: \
  --dest source/.build-cache/english-interface/build-tools/wheels \
  pyinstaller==6.22.3 'setuptools>=77' wheel
.venv/bin/python - <<'PY_TOOLS'
from pathlib import Path
from zipfile import ZipFile
base = Path('source/.build-cache/english-interface/build-tools')
for wheel in (base / 'wheels').glob('*.whl'):
    with ZipFile(wheel) as archive:
        archive.extractall(base / 'lib')
PY_TOOLS
PYTHONPATH="$PWD/source/.build-cache/english-interface/build-tools/lib" \
.venv/bin/python source/packaging/build_wheel.py --no-build-isolation source/.build-cache/english-interface/windows
.venv/bin/python - <<'PY_APP'
from zipfile import ZipFile
with ZipFile('source/.build-cache/english-interface/windows/coursegrid_studio-2.1.0-py3-none-any.whl') as archive:
    archive.extractall('source/.build-cache/english-interface/build-tools/lib')
PY_APP
PYTHON="$PWD/.venv/bin/python" \
COURSEGRID_BUILD_PYTHON="$PWD/.venv/bin/python" \
PYTHONPATH="$PWD/source/.build-cache/english-interface/build-tools/lib" \
bash source/packaging/linux/build-deb.sh source/.build-cache/english-interface/linux
```

Use the Windows build command above with that wheel. The retained current/vendor/wheelhouse already contains its pinned Windows runtime dependencies and can be passed as --wheelhouse to avoid downloading them again. Its pip --target operation populates the temporary installer payload; it does not install into the host interpreter.

Deployment validation on Ubuntu: both staged installers built successfully using the existing interpreter and locally unpacked tools. The frozen Linux CLI and extracted Windows Python application each passed all help commands, 32 alias-rejection checks, bilingual input validation, and four solves (English/Spanish with both encodings). Linux GUI installer-check passed, including summary and Clear. Windows source, launcher, metadata, and examples were inspected against the current source. Windows native installation, Windows runtime execution, and uninstallation remain unverified; host-dependent testing is not a substitute. Both assets were then promoted to distribution/ and SHA256SUMS regenerated and verified. No environment was created, no system or Anaconda package was installed, and no system installation or GitHub publication was performed.

### Promote tested builds and regenerate checksums

Only after both staged packages are validated, manually replace the two distribution assets and regenerate SHA256SUMS together:

```bash
cp source/.build-cache/english-interface/linux/coursegrid-studio_2.1.0_amd64.deb distribution/
cp source/.build-cache/english-interface/windows/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe distribution/
(cd distribution && sha256sum CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe coursegrid-studio_2.1.0_amd64.deb > SHA256SUMS)
(cd distribution && sha256sum -c SHA256SUMS)
```

Then close the desktop and install from the distribution folder if it was not already installed from staging:

```bash
sudo apt install --reinstall ./distribution/coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

### Update the existing GitHub release

No version increment or new release is required or recommended for this 2.1.0 consolidation. Commit the parser, tests, affected manuals, and (after promotion) distribution/SHA256SUMS. Installer binaries remain excluded from Git. Review unrelated local changes before staging; use `git add -p user-guide/README.md` when that file contains separate edits.

```bash
git add source/src/coursegrid_studio/cli.py source/tests/test_cli.py source/tests/test_workflow.py source/README.md \
  source/packaging/build_wheel.py source/packaging/linux/build-deb.sh
git add -p user-guide/README.md
git add distribution/SHA256SUMS
git diff --cached
git commit -m "Consolidate English CLI controls with bilingual input support"
git push origin main
```

To align the existing release's source archives, intentionally move only its tag to the reviewed release commit:

```bash
git tag -f v2.1.0 HEAD
git push --force origin refs/tags/v2.1.0
```

With GitHub CLI installed and authenticated for repository write access, replace the existing assets:

```bash
gh release upload v2.1.0 \
  distribution/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe \
  distribution/coursegrid-studio_2.1.0_amd64.deb distribution/SHA256SUMS \
  --clobber --repo agarciam/coursegrid-studio
```

Alternatively, edit the v2.1.0 release in the GitHub web interface and replace those same three assets. The release title, version, and filenames remain unchanged. If tag protection or release immutability rejects replacement, stop and resolve that policy with the repository owner; do not silently create a different version or delete the release. No deployment/publication commands above run automatically.


---

Part of the [CourseGrid Studio](https://github.com/agarciam/coursegrid-studio) project.

Developed by Andrés García.

See the main repository for licensing and citation information.
