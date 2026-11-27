<a name="coursegrid-studio-source"></a>

# CourseGrid Studio source

Build, test, and package CourseGrid Studio 2.1.0 from the repository root. Edit the Python package in `source/src/coursegrid_studio/` and the example workbooks in `user-guide/examples/`. The build scripts stage copies of the code, runtime metadata, licenses, and examples in temporary directories.

[Project overview, license, and citation](../README.md) · [User guide](../user-guide/CourseGrid_Studio_User_Guide.pdf) · [Release details and downloads](../distribution/README.md#release-210)

<a name="development-environment"></a>
<!-- Compatibility targets used by existing documentation links. -->
<a name="development-environment-link-2"></a>
<a name="development-environment-link-3"></a>

## Development environment

Use 64-bit Python 3.12. On Linux, run:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c source/packaging/runtime-constraints.txt -e ".[test]"
```

On Windows, create the environment with `py -3.12 -m venv .venv`, activate it with `.venv\Scripts\Activate.ps1` in PowerShell, then run the same pip install command. The runtime uses OR-Tools 9.15.6755 and openpyxl 3.1.5. Dependency versions are pinned in `source/packaging/runtime-constraints.txt`.

<a name="run-the-tests"></a>

## Run the tests

With the environment active, run the Python suite and the Node.js tests for Apps Script:

```bash
python -m pytest
node --test user-guide/forms/tests/intake.test.cjs
```

<a name="regression-experiments-and-coverage"></a>

### Regression experiments and coverage

| Area | What the tests check |
| --- | --- |
| Teaching examples 01–05 | Solver status, costs, idle periods, audit results, and output files. |
| Interchangeable sessions | On a modified example 01, both encodings reach objective 2 and pass the audit. The grouped model uses half as many placement variables. Both export session labels 1 and 2. The audit rejects a deliberately incorrect objective. |
| Bilingual input and roster IDs | Spanish CSV headers are accepted. Decimal references such as `001.0` and `723.0` resolve to roster IDs `001` and `723`. Inactive instructors remain ineligible. Blocking period 1 forces period 2 at a time cost of 4. Reusing the output directory fails. |
| Templates and staffing | The CLI generates runnable English and Spanish six-sheet templates. Tests cover fixed and open staffing and both encodings. The documented trial passes the audit before and after review, with the objective falling from 5 to 0 after the first-choice request is approved. The distributed template validates as supplied. |
| Reviewed responses | Validation rejects an obsolete availability response ID and detects a missing no-response exception for fixed staffing. An explicitly approved duplicate-subject exception is accepted and recorded. |
| Fixed meetings and cancellation | A two-period lab fixed across a clock break returns `INFEASIBLE` with a clock-break diagnostic. Cancellation before model construction returns `CANCELLED` and produces only the summary. |
| CLI | Explicit `solve` and option-only commands support the seed, both encodings, and first-feasible mode. Tests check an audited optimum, `solve` in the manifest and help, and rejection of Spanish command aliases. |
| Desktop | Tk tests open help and license information, load an example, validate it, solve it, and check the timetable. They skip when a graphical display is unavailable. |
| Apps Script | Simulated Google services exercise bilingual setup, review-sheet creation and initialization, preservation of manual rows, header validation, response-destination linking, recovery after interrupted setup, and synchronization after edits or deletions. Live account authorization is outside this suite. |

These are functional checks. The [experiment README](../experiments/README.md) covers teaching runs, one-seed and full-factorial experiments, longer time limits, and paired comparisons. The [example catalog](../user-guide/CourseGrid_Studio_User_Guide.pdf#nameddest=complete-example-and-template-catalog) describes the distributed workbooks.

<a name="bilingual-templates-and-review-dropdowns"></a>

### Bilingual templates and review dropdowns

Both installers include the [English template](../user-guide/examples/template.xlsx) and [Spanish template](../user-guide/examples/template_spanish.xlsx). For live setup, review decisions, updates, and export, follow the [questionnaire workflow](../user-guide/CourseGrid_Studio_User_Guide.pdf#nameddest=create-a-google-form-for-instructor-intake-optional).

<a name="build-the-linux-amd64-package"></a>

## Build the Linux amd64 package

On Ubuntu 24.04 x64, install the build tools and build the Debian package:

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv libpython3.12t64 python3-tk dpkg-dev binutils xz-utils
PYTHON=/usr/bin/python3.12 bash source/packaging/linux/build-deb.sh distribution
```

The script writes the package and its SHA-256 checksum to the output directory (`distribution/` by default). For release validation, pass a separate staging directory and keep the current installers until the new build passes.

To reinstall a validated package from `distribution/`, close the desktop application and run:

```bash
sudo apt install --reinstall ./distribution/coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

<a name="build-the-windows-x64-setup"></a>

## Build the Windows x64 setup

Build on Linux with Python 3.12, pip, NSIS 3.11 or later with amd64 Unicode stubs, and `msiextract` from `msitools`. Download these files into `source/.build-cache/current/vendor/`:

- [CPython 3.12.10 x64 embedded ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip)
- [Matching Tcl/Tk component](https://www.python.org/ftp/python/3.12.10/amd64/tcltk.msi)
- [Microsoft Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

Build the wheel, download its pinned Windows dependencies, and assemble the installer. For release validation, set `--output` to your staging directory and keep the installer filename shown below.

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

<a name="build-without-creating-or-modifying-an-environment"></a>

## Build without creating or modifying an environment

Use this recipe when the project interpreter already has the runtime dependencies and you need to avoid creating a build environment. The standard Linux build creates a temporary virtual environment, and the standard wheel build uses pip isolation. This recipe unpacks the build tools and application into an ignored staging directory. `COURSEGRID_BUILD_PYTHON` selects the existing interpreter and skips environment creation and pip installation. `PYTHONPATH` supplies PyInstaller and the staged package metadata.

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

For Windows, use the staged wheel as `--wheel` in the [Windows installer build](#build-the-windows-x64-setup). If `source/.build-cache/current/vendor/wheelhouse/` already contains the pinned Windows dependencies, pass it as `--wheelhouse` and skip the download. The installer script uses `pip --target` to populate its temporary payload.

<a name="validate-and-update-distribution-files"></a>

## Validate and update distribution files

Keep version `2.1.0` and the existing installer filenames. Both installers use the same source. Packaging skips spreadsheet lock files, and the Windows upgrade removes the two superseded intake/template workbooks.

| Check | Required evidence |
| --- | --- |
| Source and payloads | Run the [regression tests](#run-the-tests) and the teaching reproduction check. Verify version 2.1.0, current code, license notices, and examples matching `user-guide/examples/`, including both runnable templates. |
| CLI | Check help, rejection of Spanish flags, English and Spanish input, and audited solves with both encodings. Confirm that `examples` generates both templates. |
| Installed desktop | Use bundled example 01. Require `OPTIMAL`, objective 0, a passed audit, HTML export, visible objective and audit details, working help and license resources, a working **Clear** control, and no **Save examples** control. |
| Linux | Run the installed or extracted executable with `--installer-check`, bundled example 01, and a fresh output folder. The **Linux amd64 Debian package** workflow also validates and solves the example through the installed CLI. |
| Windows | On a dedicated Windows x64 host, run the PowerShell command below as administrator. It installs the package, exercises the installed desktop with the bundled workbook, and uninstalls it. This native check is required even after inspecting the payload on Linux. |

```powershell
.\source\packaging\windows\test-setup.ps1 -Setup .\distribution\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

The Windows test command assumes the installer is in `distribution/`. Adjust `-Setup` when testing a staged build.

After validation, copy both installers into `distribution/`, then generate and verify their checksums:

```bash
(cd distribution && sha256sum CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe coursegrid-studio_2.1.0_amd64.deb > SHA256SUMS)
(cd distribution && sha256sum -c SHA256SUMS)
```

Publish the source, tag, installers, and `SHA256SUMS` from the same reviewed build. Installer users can upgrade directly without a separate uninstall or pip installation. See [distribution publishing](../distribution/README.md#publishing-the-release) and the [installation and upgrade guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#nameddest=install-reinstall-or-uninstall-coursegrid-studio).

Developed by Andrés García · [CourseGrid Studio on GitHub](https://github.com/agarciam/coursegrid-studio)
