# CourseGrid Studio source

## Development environment

Run commands from the repository root. Use 64-bit Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c source/packaging/runtime-constraints.txt -e ".[test]"
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1`. Dependencies are OR-Tools 9.15.6755 and openpyxl 3.1.5; runtime transitive versions are pinned in packaging/runtime-constraints.txt.

The authoritative package is source/src/coursegrid_studio. Packaging stages installed code, runtime metadata, license notices and user-guide/examples in temporary directories. Never edit generated copies. Only current build inputs and vendor dependencies are retained in source/.build-cache/current. Obsolete application copies and build extractions have been removed.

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

The script creates the updated `.deb` and its SHA-256 checksum in distribution/ by default. Close the application, then reinstall from the repository root:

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


## Regression experiments and coverage

The [user guide catalog](../user-guide/README.md#complete-example-and-template-catalog) describes all distributed examples and templates. The [experiment README](../experiments/README.md) documents teaching-only, one-seed, full-factorial, longer-limit, and standalone paired comparisons. The following regression variants are constructed in tests rather than distributed as additional workbooks:

| Test / variant | Purpose and expected evidence |
| --- | --- |
| Five teaching cases | Assert statuses, costs, idle counts, audit, and output presence for examples 01–05. |
| Two interchangeable INTRO sessions | Compare grouped and labelled models on a modified 01 input: both OPTIMAL, objective 2; grouped has half as many placement variables. Both audits pass and session labels 1 and 2 are exported. Deliberately corrupting the reported objective is rejected by the audit. |
| Spanish CSV | Spanish table/column names and decimal instructor reference 001.0 resolve to roster ID 001; a period-1 block forces period 2, with time cost 4. Reusing the destination fails. |
| Reviewed-input revisions | An obsolete availability response ID fails validation; removing the fixed-staffing no-response exception fails; an explicitly reviewed duplicate-subject exception is accepted and recorded. |
| Fixed meeting over a clock break | Modify the resource example so a duration-two fixed lab crosses the clock break; expect INFEASIBLE and a diagnostic mentioning clock breaks. |
| Pre-cancelled model build | A cancellation event set before solving produces CANCELLED, a summary, and no timetable. This tests reporting rather than performance. |
| Decimal reference with active/inactive roster | Reference 723.0 resolves to 723 when active; an inactive instructor remains ineligible. |
| CLI explicit and compact syntax | `solve` and option-only invocations honor Spanish option aliases, seed, labelled encoding, and first-incumbent mode; assert an audited optimum and canonical manifest mode solve. Help advertises solve. |
| Desktop interaction | Operate actual Tk controls for offline help, About/license, loading a supplied example, Validate, and Solve, and check timetable output. Requires a graphical display; the test skips when Tk cannot open one. |
| Apps Script simulation | Three Node tests cover English setup, Spanish setup with English administrative values, and synchronization/review revisions and deletion handling using simulated services. They do not authorize live Google accounts. |

Execute `python -m pytest` and `node --test user-guide/forms/tests/intake.test.cjs` from the root. These are functional regression checks, not published timing measurements. The installer checks use the bundled 01 workbook and actual desktop controls to require OPTIMAL, objective 0, audit passed, HTML export, working help/license resources, visible objective/audit details, Clear behavior, and absence of Save examples. Linux CI also validates and solves that workbook through the installed CLI. Windows test-setup.ps1 installs, exercises, and uninstalls its test installation on a dedicated Windows host. None of these installer checks runs the full factorial benchmark.


## Latest release: 2.1.0 (rebuilt 2026-11-24)

Both installers are built from the same current source and report application version 2.1.0. The release adds Clear on the main toolbar, objective/audit status, detailed costs/bounds/model counts/timings, validation counts, and diagnostic findings. Save examples has been removed from the GUI and offline help; CLI example generation remains available. The comprehensive example/experiment manuals accompany the source. Solver rules, schemas, bilingual Forms, and public solve/validate/diagnose commands are unchanged.

Current deliverables are in distribution/ with a matching SHA256SUMS. Both updated installers are kept only in distribution/. The latest source, wheel, package metadata, citation, and both installers use 2.1.0. Older generated copies and old release binaries are not retained in the working tree. Vendor CPython/Tk/VC runtime dependencies retain their own upstream version numbers.

Verification: 20 Python tests including actual Tk controls, three Forms tests, CLI example solve, quick teaching reproduction, Linux package GUI check, and Windows payload source/examples inspection. The installer smoke check explicitly requires Clear and the detailed summary and rejects Save examples. Linux system installation still requires the user's sudo password. Native Windows install/uninstall remains a separate check using test-setup.ps1; Linux cross-building and inspecting the Windows setup cannot substitute for that test.

Close the existing desktop before reinstalling. Replacing files does not update an already running process. GitHub source and release assets must be uploaded separately after reviewing these local changes; editing the working tree does not replace remote assets. See distribution/README.md for the publication checklist.
