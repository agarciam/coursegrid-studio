
# CourseGrid Studio source

CourseGrid Studio 2.1.0 assigns instructors, rooms, and meeting times to university courses using OR-Tools CP-SAT.

## Source structure

Paths below are relative to `source/` in the full repository. In a source-only archive containing this directory's contents, they start at the archive root:

```text
source/
├── README.md
├── src/coursegrid_studio/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── desktop.py
│   ├── workflow.py
│   ├── tables.py
│   ├── localized.py
│   ├── inputs.py
│   ├── domain.py
│   ├── rules.py
│   ├── diagnostics.py
│   ├── model.py
│   ├── audit.py
│   ├── outputs.py
│   └── examples.py
├── tests/
│   ├── test_cli.py
│   ├── test_desktop.py
│   ├── test_packaging.py
│   └── test_workflow.py
└── packaging/
    ├── build_wheel.py
    ├── launcher.py
    ├── runtime-constraints.txt
    ├── linux/
    │   ├── CourseGridStudio.spec
    │   ├── build-deb.sh
    │   ├── coursegrid-studio.desktop
    │   └── entry.py
    └── windows/
        ├── build_embedded.py
        ├── embedded-readme.txt
        ├── embedded.nsi
        └── test-setup.ps1
```

Each entry is explained below in tree order. Filenames belong to their nearest parent directory above.

| Entry | Responsibility |
| --- | --- |
| `source/` | Source documentation, Python package, tests, and installer recipes within the full repository. |
| `README.md` | This developer guide: architecture, source installation, tests, and release builds. |
| `src/coursegrid_studio/` | Importable application package shared by the desktop, CLI, and experiments. |
| `__init__.py` | Exposes `__version__` by reading the installed `coursegrid-studio` distribution metadata. |
| `__main__.py` | Calls `cli.main()` for `python -m coursegrid_studio` and returns its exit status. |
| `cli.py` | Parses commands and options, invokes the shared workflow or example generator, and maps reports to process exit codes. |
| `desktop.py` | Implements Tk widgets, background execution, progress display, cancellation, help, and result opening. |
| `workflow.py` | Coordinates input preparation, the requested operation, audit, and output publication for both interfaces. |
| `tables.py` | Defines table schemas, reads XLSX/CSV records, applies localized mappings, and hashes consumed input bytes. |
| `localized.py` | Defines Spanish table/header aliases and translates supported input values into canonical values. |
| `inputs.py` | Validates records and review revisions, resolves references, and constructs the normalized scheduling problem. |
| `domain.py` | Defines shared dataclasses for resources, courses, placements, meetings, and the problem, plus input-error helpers. |
| `rules.py` | Enumerates legal placements, groups sessions by fixed-rule signatures, and calculates placement penalties for the model, diagnostics, and audit. |
| `diagnostics.py` | Checks legal-placement coverage and optimistic capacity bounds to explain necessary-condition failures without solver search. |
| `model.py` | Builds grouped or labelled CP-SAT variables and constraints, minimizes costs, controls search and cancellation, and decodes solutions. |
| `audit.py` | Checks decoded coverage and hard constraints and recomputes objective costs independently of solver variables. |
| `outputs.py` | Writes reports and timetables into a fresh destination and supplies input-workbook and CSV writers. |
| `examples.py` | Defines synthetic teaching cases and generates example files and English/Spanish templates using those writers. |
| `tests/` | Regression suite for the package and its two interfaces. |
| `test_cli.py` | Checks command routing, arguments, exit codes, and generated reports, including rejection of unsupported Spanish CLI flags. |
| `test_desktop.py` | Tests report formatting, license/help resources, and the example workflow through Tk widgets; GUI tests skip when no display is available. |
| `test_packaging.py` | Checks that the Windows runtime assembly includes the Tcl/Tk DLLs and their matching `zlib1.dll`, using a simulated MSI extraction. |
| `test_workflow.py` | Checks input compatibility, review handling, constraints, diagnostics, encodings, costs, audit, and exports through the shared workflow. |
| `packaging/` | Shared build utilities, dependency pins, and platform-specific installer resources. |
| `build_wheel.py` | Stages package inputs from the full repository and invokes pip to build a wheel without leaving build copies in editable sources. |
| `launcher.py` | Starts the packaged desktop, configures bundled Tcl/Tk where needed, and implements the installed `--installer-check` smoke test. |
| `runtime-constraints.txt` | Pins runtime dependency versions used by installation and build commands. |
| `linux/` | Ubuntu amd64 freezing and Debian packaging resources. |
| `CourseGridStudio.spec` | Configures PyInstaller analysis, package metadata, shared-library handling, and the frozen application directory. |
| `build-deb.sh` | Builds the frozen payload, adds documentation, examples, launchers, and Debian metadata, then writes the package and checksum. |
| `coursegrid-studio.desktop` | Registers the installed desktop application in the Linux application menu. |
| `entry.py` | Dispatches the frozen Linux executable to the CLI when passed `--cli`, otherwise to the shared packaged launcher. |
| `windows/` | Embedded Python payload assembly, NSIS setup resources, and native installer verification. |
| `build_embedded.py` | Combines the application wheel, Windows dependency wheels, embedded Python, Tcl/Tk, and redistributable, then invokes NSIS. |
| `embedded-readme.txt` | Provides the introductory text shipped with the Windows application. |
| `embedded.nsi` | Defines NSIS installation, shortcuts, runtime setup, upgrade handling, and uninstallation. |
| `test-setup.ps1` | Installs the setup on Windows, exercises the installed desktop with its bundled example, checks results, and uninstalls it. |

A source-only archive is not an installable repository by itself. Keep this directory at `source/` beneath the repository root: installation needs the root `pyproject.toml`; the wheel builder also copies `README.md`, `LICENSE`, and `CITATION.cff` from that root. Installer builds additionally use `user-guide/` for documentation and examples. Questionnaire tests live at `user-guide/forms/tests/`, and reproduction tools at `experiments/`, outside this source tree. Obtain the full repository for the commands below.

## Main functionality

This section traces the implementation. For operating instructions, command syntax, search controls, status meanings, and input rules, see the [user guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1). Links to that PDF open page 1; use its contents to choose a section.

**Entry points.** The installed commands resolve to `cli.main()` and `desktop.main()`. The CLI parses subcommands into a workflow mode and `model.Options`; the desktop dispatches the same modes from a background worker, forwarding progress through its UI queue and cancellation through an event. Both invoke `workflow.run()`.

**Input to normalized problem.** The workflow validates search options, then `tables.read_tables()` reads the workbook or CSV folder and hashes the consumed input bytes. Its schema and `localized.py` mappings normalize English and Spanish records before `inputs.prepare()` checks structure, references, calendar times, limits, and intake revisions. Preparation builds a `domain.Problem`: reviewed availability becomes blocks or costs, reviewed eligibility supplies open-staffing candidates, and explicit assignments restrict the course to its fixed instructor. Validate mode returns the counts and review exceptions here without entering the output pipeline.

**Diagnosis and model construction.** Diagnose mode passes the normalized problem to `diagnostics.diagnose()`. It combines placements from `rules.PlacementRules` with optimistic capacity bounds to identify excluded session classes, impossible daily patterns, and insufficient resource capacity. These are necessary-condition checks, not a solver search or proof of feasibility. Solve mode calls `model.solve()`, which invokes `compile_model()` to connect instructor-selection variables to session placements. Coverage, collisions, loads, fixed placements, room requirements, blocks, and daily patterns are hard constraints. Preference costs enter the objective and cannot relax those constraints.

The model minimizes `subject_weight * subject_cost + time_weight * time_cost + gap_cost`. Assignment costs attach to instructor-selection variables, placement costs to occupied time, and gap costs to internal idle-period indicators. The audit reconstructs these components from the decoded rows. The [user guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1) explains ranks and objective costs, so their input conventions are not repeated here. Grouped and labelled encodings use the same constraints and costs; `rules.session_classes()` groups sessions by fixed-rule signatures for the grouped model. The desktop always selects that encoding.

**Verification and publication.** When a timetable exists, `audit.audit()` checks decoded meetings independently of CP-SAT Boolean variables and recomputes the objective before export. An audit failure stops publication. When no timetable exists, the workflow adds diagnostics instead. `outputs.write_outputs()` stages all files and publishes them together in a fresh destination. It writes `summary.json` and `manifest.json`, then either `diagnostic.txt` or the audited `timetable.xlsx`, `timetable.csv`, `timetable.html`, and `assignments.csv`. The manifest records the input hash, software environment, operation, options, and status. See [Results and input rules](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1) for using these files.


<a name="development-environment-link-3"></a>

## Install from source

Use 64-bit Python 3.12 (the supported range is `>=3.12,<3.13`), pip, and Tk for the desktop. Run all commands below from the **full repository root**, where `pyproject.toml` is located, unless a command explicitly changes directory. On Ubuntu 24.04, install `python3.12`, `python3.12-venv`, and `python3-tk`. On Windows, use the Python 3.12 x64 installer with pip and Tcl/Tk enabled; the `py` launcher must be available. Package installation and dependency downloads require network access.

**1. Create and activate a virtual environment.**

Linux (Bash)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**2. Install the application and test dependencies** on either platform.

```text
python -m pip install -c source/packaging/runtime-constraints.txt -e ".[test]"
```

**3. Verify the installation.**

```text
coursegrid-studio --version
```

Expect `2.1.0`. For a first run, follow [Solve your first timetable](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1) using the installed source environment.

<a name="regression-experiments-and-coverage"></a>

## Run the tests

From the repository root, use the environment installed above so that pytest can import `coursegrid_studio`. The optional questionnaire tests require Node.js and the full repository.

```bash
python -m pytest
node --test user-guide/forms/tests/intake.test.cjs
```

For benchmark and reproduction commands, see the [experiment guide](../experiments/README.md).

## Build the Linux amd64 package

On Ubuntu 24.04 x64, install the build tools and build the Debian package from the repository root. This default build creates its own environment; activating `.venv` is not required.

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv libpython3.12t64 python3-tk dpkg-dev binutils xz-utils
PYTHON=/usr/bin/python3.12 bash source/packaging/linux/build-deb.sh distribution
```

The script writes the package and its SHA-256 checksum to the output directory (`distribution/` by default).

For installation or reinstallation of the built package, follow the [installation guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1).

## Build the Windows x64 setup

Build on Linux using the activated Python 3.12 environment, NSIS 3.11 or later with amd64 Unicode stubs, and `msiextract` from `msitools`. Both tools must be on `PATH`; the NSIS compiler and resources must come from the same installation. From the repository root, create the download directory:

```bash
mkdir -p source/.build-cache/current/vendor
```

Download these files into that directory, retaining their filenames and leaving them unextracted:

- [CPython 3.12.10 x64 embedded ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip)
- [Matching Tcl/Tk component](https://www.python.org/ftp/python/3.12.10/amd64/tcltk.msi)
- [Microsoft Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

Build the wheel, download its pinned Windows dependencies, and assemble the installer.

```bash
cache=source/.build-cache/current
vendor="$cache/vendor"
python source/packaging/build_wheel.py "$cache/windows"
wheel=$cache/windows/coursegrid_studio-2.1.0-py3-none-any.whl
python -m pip download --only-binary=:all: --platform win_amd64 \
  --python-version 3.12 --implementation cp --abi cp312 \
  -c source/packaging/runtime-constraints.txt --dest $vendor/wheelhouse "$wheel"
python source/packaging/windows/build_embedded.py \
  --wheel "$wheel" --wheelhouse $vendor/wheelhouse \
  --python-zip $vendor/python-3.12.10-embed-amd64.zip \
  --tk-msi $vendor/tcltk.msi --vc-redist $vendor/vc_redist.x64.exe \
  --output distribution/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

For tools outside `PATH`, pass `--makensis /path/to/makensis` and `--msiextract /path/to/msiextract` to `build_embedded.py`. Set `NSISDIR` to the matching NSIS resource directory if needed. Confirm the compiler reports a final `Output:` line and the builder produces the requested `.exe`; a Linux build still needs the native Windows checks below.

The payload includes `zlib1.dll` from the same Tcl/Tk MSI as `_tkinter.pyd`, `tcl86t.dll`, and `tk86t.dll`. Tcl depends on this DLL; copying it explicitly allows Tkinter to load before any solver library imports. Build a replacement into `distribution/staging/` and run the unchanged Windows verification script before replacing the released installer or updating `SHA256SUMS`. A successful manual launch alone does not establish that the isolated installer check passes.


## Validate a release

Run these checks from the repository root before publishing:

1. Build both installers in `distribution/staging/`, keeping the published files until testing passes.
2. Run the tests and the reproduction checks in the [experiment guide](../experiments/README.md). Confirm both templates, the license, and help are included.
3. Test the installed application on Linux and Windows using example 01. Require `OPTIMAL`, objective `0`, audit `passed`, and `timetable.html`.

**Linux:** Install the staged Debian package. Run `coursegrid-studio-gui --installer-check INPUT OUTPUT`, replacing `INPUT` with `/usr/share/coursegrid-studio/examples/01-start.xlsx` and `OUTPUT` with a new results folder. Also validate and solve that example with the installed CLI.

**Windows:** On a dedicated Windows x64 test machine, open PowerShell as administrator and run:

```powershell
$setup = ".\distribution\staging\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe"
.\source\packaging\windows\test-setup.ps1 -Setup $setup
```

The script installs, tests, and uninstalls the application.

[Release and publishing instructions](../distribution/README.md#publishing-the-release)

Developed by Andrés García · [CourseGrid Studio on GitHub](https://github.com/agarciam/coursegrid-studio)
