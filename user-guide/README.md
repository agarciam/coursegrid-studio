# CourseGrid Studio

CourseGrid Studio creates weekly course timetables. It assigns instructors, time slots and rooms, checks the result against the input rules, and exports Excel, CSV and HTML. Use an Excel workbook or a folder of CSV tables as input.

## Install the desktop application

Download the installer for your platform from [distribution](../distribution/README.md). Both installers include the Python runtime and OR-Tools. Timetable generation runs locally.

| Platform | Installation |
| --- | --- |
| Windows x64 | Run `CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe`. Open **CourseGrid Studio** from the Start menu. |
| Ubuntu 24.04 LTS or Debian 13, x64 | From the download folder run `sudo apt install ./coursegrid-studio_2.1.0_amd64.deb`. Open **CourseGrid Studio** from the application menu or run `coursegrid-studio-gui`. |

## Reinstall or update the desktop application

Close CourseGrid Studio and download the replacement installer for your platform from [distribution](../distribution/README.md). Use the newly downloaded file even if its name and version match the installed copy; a rebuilt installer can contain fixes under the same version number. Save any edited inputs or results stored inside the application installation folder to a separate folder before reinstalling.

**Windows x64:** Run the replacement `CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe` and complete the installation. It replaces the application in its installation folder. Then reopen **CourseGrid Studio** from the Start menu.

**Linux (Ubuntu or Debian):** From the folder containing the replacement `.deb`, run:

```bash
sudo apt install --reinstall ./coursegrid-studio_2.1.0_amd64.deb
```

`--reinstall` replaces the installed files even when the package version is unchanged. Then reopen **CourseGrid Studio** or run `coursegrid-studio-gui`.

To check the replacement installation, press **F1** to open Quick Start, or click **About** and select **View MIT License**. On Linux, you can also validate the installed sample:

```bash
coursegrid-studio validate --input /usr/share/coursegrid-studio/examples/01-start.xlsx
```

For a source installation, reinstall using the project's virtual environment from the directory containing `pyproject.toml`:

```bash
# Linux
.venv/bin/python -m pip install --force-reinstall --no-deps .
```

```powershell
# Windows PowerShell
.\.venv\Scripts\python.exe -m pip install --force-reinstall --no-deps .
```

These source commands replace the application package while keeping the existing dependencies. Use them for code updates within the same version; follow the source installation steps below when dependencies also change. Activate that virtual environment when running its command-line tools.

## Uninstall the desktop application

Close CourseGrid Studio before uninstalling.

**Windows:** Open **Settings → Apps → Installed apps**, find **CourseGrid Studio**, select **Uninstall**, and follow the prompts.

**Linux (Ubuntu or Debian):** Run the following command in a terminal:

```bash
sudo apt remove coursegrid-studio
```

## Solve your first timetable

1. Click **Excel** and open `user-guide/examples/01-start.xlsx`. For the desktop installation, Windows exposes the sample through **CourseGrid Studio Example Files**. Linux installs the samples in `/usr/share/coursegrid-studio/examples/`.
2. Select a writable results folder and click **Validate**. This checks the input tables and references.
3. Click **Solve**, then **Open result**. The first example should report `OPTIMAL`, objective 0 and an audit that passed.

Click **Help** or press **F1** for an offline guide to the example workflow and loading your own input. The **About** button shows the version and design credit; **View MIT License** opens the full license in a read-only window.

## Main functionalities: Validate, Diagnose, and Solve

The desktop and command line use the same validation and scheduling workflow. Click **Solve** in the desktop or use the `solve` subcommand on the command line.

### Validate

Use **Validate** before diagnosing or running a timetable. It checks required tables and columns, identifiers and references, calendar times, numeric limits, active instructors, and reviewed availability and eligibility decisions. Decimal-formatted instructor references such as `123.0` are matched to an existing roster ID such as `123`.

Select an Excel workbook or CSV folder and click **Validate**, or run:

```bash
coursegrid-studio validate --input user-guide/examples/01-start.xlsx
```

A successful check prints `VALIDATED`, course and instructor counts, and any authorized review exceptions. Validation creates no results folder. It confirms that the input is accepted; it does not establish that a timetable exists.

### Diagnose

Use **Diagnose** to look for contradictions before spending time on a solver search. It validates the input, then checks legal placements, fixed rules, time blocks, clock breaks, room requirements, daily session rules, and capacity bounds for courses, instructors, groups and rooms. Findings identify the affected courses and relevant fixed rules.

Select an input and a writable results folder, then click **Diagnose**, or run:

```bash
coursegrid-studio diagnose --input user-guide/examples/01-start.xlsx --output runs/start-diagnosis
```

The report has status `DIAGNOSED`. Read `diagnostic.txt` for explanations and `summary.json` for structured findings. An empty findings list means these checks found no contradiction; it does not prove feasibility. Diagnose does not search for a timetable, and search settings do not affect it.

### Solve

Use **Solve** to assign eligible instructors, periods and rooms while enforcing the hard rules and minimizing the configured preference and gap costs. The application validates the input first, searches with OR-Tools CP-SAT, and audits any timetable before exporting it.

Select an input and a writable results folder, adjust the search settings if needed, and click **Solve**, or run:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start --seconds 120 
--workers 1 --seed 42 --encoding grouped
```

To stop as soon as a feasible timetable is found, add `--first` or select **First feasible timetable** in the desktop. Otherwise, the solver continues improving the objective until it proves optimality or reaches the search limit.

| Result | Meaning |
| --- | --- |
| `OPTIMAL` | A feasible timetable was found and its objective was proven optimal. |
| `FEASIBLE` | A timetable was found, but optimality was not proven. |
| `INFEASIBLE` | The solver proved that no timetable satisfies the current rules. |
| `UNKNOWN` | The search ended without finding a timetable or proving infeasibility. |
| `MODEL_INVALID` | The solver rejected the model. |
| `CANCELLED` | Cancellation occurred while building the model. Cancellation during search is also recorded by the report's `cancelled` field. |

Click **Cancel** in the desktop or press **Ctrl+C** during a command-line run to request cancellation. If a timetable has already been found, it is audited before export. Without a timetable, the application writes diagnostic checks alongside the report.

### Desktop options and controls

| Control | Default / behavior |
| --- | --- |
| **Input**, **Excel**, **CSV folder** | Enter a path or browse for an `.xlsx` workbook or a folder of CSV tables. |
| **Results folder**, **Browse** | Choose a writable parent folder. Defaults to `runs` under the application's working directory. Diagnose and Solve create a new `run-<timestamp>` subfolder for each operation. Validate does not use this field. |
| **Seconds** | `60`. Positive, finite solver search limit in seconds; model building, auditing and export take additional time. Applies to Solve. |
| **Workers** | `1`. Integer from `1` to `128`; controls parallel CP-SAT search workers. More workers can change search results and increase resource use. Applies to Solve. |
| **Seed** | `42`. Integer from `0` to `2147483647`; controls solver randomization. A fixed seed and one worker help reproduce searches, although time limits and runtime differences can affect results. Applies to Solve. |
| **First feasible timetable** | Unchecked. When checked, stops search after the first feasible solution. Applies to Solve. |
| **Save examples** | Generates synthetic examples and a template in a new timestamped subfolder of the selected folder, then selects `01-start.xlsx`. |
| **Help** (question-mark icon) | Opens the offline Quick Start guide; also available with F1. |
| **About** (information icon) | Shows the application version, design credit, copyright and View MIT License action. |
| **Cancel** | Requests cancellation of an active Solve operation. |
| **Open result** | Opens `timetable.html` when available, otherwise `diagnostic.txt`. |

### Understanding Seconds, Workers, and Seed

**Seconds** sets the maximum solver search time. With `60`, the solver can search for up to 60 seconds; it can finish sooner if it proves optimality or infeasibility, or if **First feasible timetable** is enabled and a solution is found. Loading the input, building the model, auditing and writing files add time outside this limit. Increase it, for example to `300`, when a run returns `UNKNOWN` or when you want to give a `FEASIBLE` result more time to improve or prove optimality. More time does not guarantee a solution or a better objective.

**Workers** sets how many CP-SAT search workers can run in parallel. The default `1` is useful for repeatable comparisons and modest resource use. On a machine with enough CPU capacity and memory, try `4` or `8` to explore the search in parallel. More workers can use more CPU and memory and do not guarantee a faster or better result. Parallel runs may produce different timetables even with the same seed.

**Seed** selects the solver's randomization sequence. Keep the default `42` when comparing input changes; try another value, such as `7`, to explore a different search path. A larger seed is not better and does not increase the search time or solution quality by itself. For more repeatable experiments, keep the input, seed, worker count, encoding and software versions fixed, and use one worker. Time limits and machine performance can still affect the outcome, so a fixed seed does not guarantee an identical timetable.

For example, this run allows five minutes of search with four workers and seed 7:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start-300s --seconds 300 --workers 4 --seed 7
```

These settings affect Solve only. Validate and Diagnose do not perform a solver search.

### First feasible timetable

Select **First feasible timetable** in the desktop, or add `--first` on the command line, to stop searching as soon as the solver finds a timetable satisfying all hard constraints. The timetable still passes the same audit before export. This option is off by default.

Use it when you need an initial workable schedule quickly. The first timetable may have higher preference or gap penalties than one found by a longer optimization search. A feasible result does not establish that the objective is optimal; check the reported status. The solver may still report `OPTIMAL` if it can establish optimality immediately.

Leave this option unchecked to let the solver continue seeking a better objective and a proof of optimality within the Seconds limit. With either setting, the solver can finish sooner when it proves optimality or infeasibility. If no timetable is found before the search limit, the result can be `UNKNOWN`; enabling this option does not guarantee a timetable.

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start-first --seconds 300 --first
```

This example allows up to five minutes of search but stops earlier when the first feasible timetable is found. In Spanish option syntax, use `--primera-solucion`. The setting applies only to Solve.

### Model encoding

`--encoding` controls how the solver represents course sessions internally. It applies only to Solve (`solve`) and accepts `grouped` or `labelled`. **The default is `grouped` in both the desktop and command line**, so you can omit the flag for normal use. The desktop always uses `grouped` and has no encoding selector.

With **`grouped`**, interchangeable sessions of the same course share placement choices. For example, if two sessions have identical requirements, swapping their session numbers produces an equivalent timetable. Grouping avoids representing those equivalent choices separately and can reduce the number of model variables. Sessions with different fixed requirements remain in separate classes; grouping preserves their restrictions. Exported timetables still include individual session numbers.

With **`labelled`**, each session has its own placement variables, including sessions with identical requirements. This representation is useful for comparing model size and solver performance with the grouped encoding. It can produce a larger model when many sessions are interchangeable.

Both encodings enforce the same scheduling rules and objective. They can take different amounts of time and return different feasible timetables or objective values within a time limit. Grouping does not guarantee a faster search on every input. For routine scheduling, keep the default; use `labelled` for model comparison experiments.

These commands show the default and the explicit alternative. Each uses a separate results directory:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/grouped
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/labelled --encoding labelled
```

The first command is equivalent to adding `--encoding grouped`. For a controlled comparison, keep the input, Seconds, Workers, Seed and First feasible timetable setting the same for both runs.

### Command-line options

The examples below assume the terminal is in the repository root and the installed command is available. For a source installation, activate its virtual environment first. On Linux, installed sample workbooks are also available under `/usr/share/coursegrid-studio/examples/`. Quote paths containing spaces.

| Option | Applies to | Default / explanation |
| --- | --- | --- |
| `--input PATH`, `--entrada PATH` | `validate`, `diagnose`, `solve` | Required. An `.xlsx` workbook or CSV table folder. |
| `--output PATH`, `--salida PATH` | `diagnose`, `solve` | `output`. Must be a new directory; existing result directories are not overwritten. |
| `--seconds N`, `--segundos N` | `solve` | `60`. Positive, finite search limit in seconds; excludes model building, auditing and export. |
| `--workers N`, `--trabajadores N` | `solve` | `1`. Integer from `1` to `128` for parallel search workers. |
| `--seed N`, `--semilla N` | `solve` | `42`. Integer from `0` to `2147483647` for solver randomization. |
| `--first`, `--primera-solucion` | `solve` | Off. Stop after the first feasible solution. |
| `--encoding grouped` | `solve` | Default. Groups interchangeable course sessions to reduce equivalent placement choices. |
| `--encoding labelled` | `solve` | Models sessions separately. Enforces the same scheduling rules and objective; useful for comparison experiments. |
| `-h`, `--help` | Main command or any subcommand | Show usage and available options. |
| `--version` | Main command | Print the application version. |

Additional commands and compatibility forms:

```bash
coursegrid-studio --help
coursegrid-studio solve --help
coursegrid-studio --version
coursegrid-studio examples generated-examples
coursegrid-studio --entrada user-guide/examples/01-start.xlsx --salida runs/first --primera-solucion
coursegrid-studio --validar --entrada user-guide/examples/01-start.xlsx
coursegrid-studio --diagnosticar --entrada user-guide/examples/01-start.xlsx --salida runs/diagnosis
```

`examples DIRECTORY` generates synthetic workbooks and a template in a new directory. In the compact form without a subcommand, the default action is Solve; `--validar` selects Validate and `--diagnosticar` selects Diagnose. Search options affect only Solve, including when supplied in the compact form.

The CLI prints its report as JSON after progress messages. Exit codes are `0` for success, `1` for input/application errors or an invalid model, `2` for infeasibility, an unresolved search (`UNKNOWN`), or diagnostic findings, and `130` for cancellation.

### Results and input rules

Every Diagnose or Solve operation needs a new output directory on the command line; the desktop creates one automatically. Both operations write `summary.json` and `manifest.json`, which records the input hash, environment and run options.

| File | Contents / when written |
| --- | --- |
| `summary.json` | Status, review exceptions, and diagnostic or solver results. Solve reports include objective and bound information. |
| `manifest.json` | Input SHA-256, software environment, operation, options and status. |
| `diagnostic.txt` | Capacity-check explanations for Diagnose or a Solve with no timetable. |
| `timetable.xlsx`, `timetable.csv`, `timetable.html` | Audited timetable in spreadsheet, tabular and printable formats, when a solution exists. |
| `assignments.csv` | Selected instructor for each course, when a solution exists. |

Copy [template.xlsx](examples/template.xlsx) to prepare a new offer. See the [input reference](#input-reference) for the columns and scheduling rules. The [Google Forms guide](#create-a-google-form-for-instructor-intake) explains how to create an English or Spanish questionnaire and export a reviewed workbook. The scheduler accepts reviewed workbooks with English or Spanish table headers.


# Input reference

Use one Excel workbook with named sheets or one folder with a comma-separated UTF-8 file per table, for example `courses.csv`. Copy [the editable template](examples/template.xlsx) or start from [the first example](examples/01-start.xlsx). Keep identifiers consistent across tables. Enter identifiers and ranges as text in Excel, especially IDs with leading zeroes and period ranges like `2-4`. Column order is flexible. Names are optional display labels and default to their IDs.

The scheduler also accepts reviewed Spanish workbooks. A reference such as `1234.0` is resolved to instructor ID `1234` only when `1234.0` has no exact catalog match and `1234` is in the instructor catalog. The [Google Forms guide](#create-a-google-form-for-instructor-intake) explains how to export the reviewed workbook.

## Core tables

| Table | Required columns | Other columns and defaults |
| --- | --- | --- |
| `days` | `day` | `order` follows row order when left blank throughout. Otherwise give each day a distinct number. |
| `periods` | `period`, `start`, `end` | Number from 1 without gaps. Use equal-length periods and times in `HH:MM`. Leave clock breaks between periods as needed. |
| `instructors` | `id` | `name`, `max_daily` defaults to the number of periods, `min_weekly` defaults to 0, `max_weekly` defaults to the number of weekly slots, `active` defaults to 1, `gap_penalty` defaults to 0 and `allow_no_response` defaults to 0. |
| `groups` | `id`, `size` | `name`, `max_daily` defaults to the number of periods. A group represents a cohort whose courses may not overlap. |
| `rooms` | `id`, `capacity`, `type` | `name`. Use consistent names for types such as `lab` and `classroom`. |
| `courses` | `id`, `group`, `sessions`, `duration` | `name`, `subject`, `instructor`, `room_type`, `distinct_days`, `max_daily`, `consecutive`, `min_block`. See below. |

Each course is one offering for one group. A subject can appear in several offerings. Enter `sessions` per week and `duration` in whole periods per session. Supply `subject` for open staffing and leave `instructor` blank. A filled `instructor` fixes staffing for that course. If both the instructor is fixed and the subject is blank, the course ID is used as the subject. `room_type` defaults to `*` (all types). Room capacity still applies. Use `0` or `1` for switches.

| Course field | Rule |
| --- | --- |
| `distinct_days` | Default 0. A value of 1 allows at most one session of this course on each day. |
| `max_daily` | Defaults to the number of periods in a day. Counts occupied periods, including every period in a multi-period session. |
| `consecutive` | Default 0. A value of 1 requires all meetings of the course on any occupied day to form one block in one room. A clock break splits a block. |
| `min_block` | Default 0. A positive value activates the one-block, one-room rule and requires that many periods on each occupied day. Empty days are allowed. |

Instructor and group loads also count occupied periods. An inactive instructor is excluded, and a course cannot be fixed to an inactive instructor.

## Staffing, hard blocks and preferences

| Table | Columns and interpretation |
| --- | --- |
| `subjects` | Optional catalog with `id`, `name` and `semester`. If supplied, it must contain the subjects used by courses and eligibility rows. Without it, course subject IDs form the catalog. |
| `eligibility` | `instructor`, `subject`, `rank`, `status`, `experience`, `response_id`. Ranks 1–6 contribute rank minus one. In direct mode, a blank rank defaults to 1 and a blank status to `APPROVED`. `REJECTED` excludes a pair from open staffing. `experience` may be `YES`, `NO` or `UNDECLARED` and is metadata. A fixed instructor preserves a recorded rank or contributes cost 5 when no pair is recorded. |
| `blocks` | `entity`, `id`, `day`, `period`. Any blocked occupied period rules out the placement. Day and period selectors can be individual values, `*` or inclusive ranges such as `Mon-Wed` and `2-4`. Overlapping ranges combine. |
| `fixed` | `course`, `session`, `day`, `period`, `room`. `period` is a required start. Use a session number (1 through the number of sessions) or `*` to address every session. Blank day or `*` allows any day. Blank room allows any eligible room. A wildcard rule and a numbered rule both apply to that session. |
| `preferences` | `entity`, `id`, `day`, `period`, `penalty`. Day and period may be individual or `*`. Each matching occupied period adds the integer penalty. Distinct matching rules and reviewed avoidance charges add. |
| `settings` | `key`, `value`. Set `subject_weight` (default 1), `time_weight` (1) or `avoidance_penalty` (3). Each takes an integer from 0 to 1000. |

Scope a block or preference to `global` with ID `*`, or to a specific `instructor`, `group`, `course` or `room`. Blank day or period means all for these two tables. A period-3 block rules out both a one-period session starting in period 3 and a two-period session starting in period 2 that occupies period 3. A room fixed explicitly must still fit the group, match the requested type and be available for the whole session.

## Optional reviewed intake

For direct scheduling, enter approvals in `eligibility` and rules in `blocks` and `preferences`. The presence of `availability` or `reception` enables reviewed intake.

- In `reception`, use `instructor`, `status`, `response_id`, and optionally `date` and `detail`. An active instructor needs an `OK` current response and one reviewed availability row per day and period. When the response ID changes, review the corresponding rows again.
- In `availability`, use `instructor`, `day`, `period`, `decision`, `response_id` and optionally `answer`. `AVAILABLE` adds no rule, `PREFERENCE` charges `avoidance_penalty` and `BLOCK` forbids the slot. Use decisions for administrative review. The captured answer is metadata.
- In `eligibility`, use the same response ID or `MANUAL` for an administrative pair. Resolve pending decisions for open staffing. If someone is fixed to a course, the explicit course assignment authorizes that pairing and the loads, availability and placement rules still apply.
- Set `allow_no_response=1` only for an instructor with a fixed course who has no availability rows and either no reception row or `NO_RESPONSE` with a blank response ID. That instructor can teach only explicitly assigned courses in that run. To accept a reviewed duplicate-subject error, record `status=ERROR`, `allow_duplicate_subjects=1` and a JSON list consisting only of entries like `["Duplicate subject: S1"]`. The summary records this exception.

### Google Forms capture

The [form setup guide](#create-a-google-form-for-instructor-intake) explains how the administrative workbook creates the Google Form, reads submissions, assigns response revisions and stages the three reviewed sheets. A successful validation checks the workbook structure and review decisions. Run the optimizer to determine feasibility.

# Create a Google Form for instructor intake

The intake scripts create a linked Google Form in English or Spanish. The administrative menu, worksheet headers and review codes use English in both cases. Download the reviewed workbook as an Excel file for CourseGrid Studio. The [input reference](#input-reference) defines the scheduler fields and status codes.

## Set up the workbook and script

1. Upload [07-forms-intake.xlsx](examples/07-forms-intake.xlsx) for the synthetic trial or [forms-template.xlsx](examples/forms-template.xlsx) for a new teaching offer. Open it in Google Sheets. If it opens as an Excel file, choose **File → Save as Google Sheets**. Work in the resulting Google spreadsheet. [Google Sheets Excel guidance](https://support.google.com/docs/answer/9331167?hl=en)
2. Fill the six core sheets `days`, `periods`, `instructors`, `groups`, `rooms` and `courses`. Leave the headers intact on `reception`, `availability` and `eligibility`. The `subjects` catalog is optional. When present, its `id` column supplies the subject dropdown choices. Otherwise, the script uses the subjects in `courses`, with the course ID as the subject for fixed staffing when that field is blank.
3. In the administrative spreadsheet, choose **Extensions → Apps Script**. Create the two script files [`Intake.gs`](forms/Intake.gs) and [`Review.gs`](forms/Review.gs) using the contents supplied here. In **Project Settings**, enable **Show “appsscript.json” manifest file in editor** and copy in the supplied manifest. The manifest selects the V8 JavaScript runtime, the time zone and the Advanced Sheets service used for the review write. If the script uses a standard Google Cloud project, enable the Google Sheets API in that project. [Manifest documentation](https://developers.google.com/apps-script/concepts/manifests) · [Advanced services](https://developers.google.com/apps-script/guides/services/advanced)
4. Choose the questionnaire language. Run `setupIntake` for English or `setupIntakeSpanish` for Spanish in the Apps Script editor. The **CourseGrid Studio** menu also offers **Set up English form** and **Set up Spanish form** after the workbook is reopened. Authorize the requested Forms and Sheets access for the account that manages the workbook. The execution log and **Show form links** provide the edit and response links.
5. Open the edit link, choose the intended respondent access and publish the form to make its respondent link usable. Submit a trial response. Choose **CourseGrid Studio → Sync responses**, or run `syncResponses` from the Apps Script editor. The linked response tab keeps the original answers. [Google Forms response destinations](https://support.google.com/docs/answer/2917686?hl=en)

## Questions generated by the script

| Form element | Values and purpose |
| --- | --- |
| Instructor | Required dropdown drawn from active rows of `instructors`. Each option shows the ID and the name when present. |
| Availability grid | One required multiple-choice grid per day in `days`. Each row shows a period and its time interval. |
| Subject request | Up to five optional subject choices. The first choice has rank 1 and the fifth has rank 5. Each subject appears at most once in a valid response. |
| Teaching experience | Optional for each requested subject. Synchronization records `YES`, `NO` or `UNDECLARED` for the coordinator. |
| Notes | Optional comments for the coordinator. Read them in the linked responses tab. |

| English form | Spanish form | Value in `availability.answer` |
| --- | --- | --- |
| Available | Disponible | `Available` |
| Prefer to avoid | Prefiero evitarlo | `Prefer to avoid` |
| Unavailable | No disponible | `Unavailable` |

Run the setup function for the linked form's language again to refresh instructor and subject choices. The workbook stores its form language, question IDs and period grid. Start with a new intake workbook for a different calendar or questionnaire language.

## Review the responses

**Sync responses** selects the most recent submission for each active instructor. It stores a response revision consisting of the Forms response ID and a hash of the submission time and answers. This identifies a particular set of responses even when an instructor edits a submission. Synchronization keeps decisions for an unchanged revision and marks response-based decisions **PENDING** for a changed revision. The three staged sheets are written in one Sheets API batch update. The script uses a lock to keep synchronization runs from overlapping. Complete manual edits between synchronization runs. [Sheets batch update](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate)

| Sheet | What to check or enter |
| --- | --- |
| `reception` | One row per active instructor. `OK` denotes a structurally valid submission. `NO_RESPONSE` denotes an instructor without a current response. `ERROR` gives the invalid fields in `errors`. Use `detail` for a review note linked to that response. |
| `availability` | One row per instructor, day and period. The raw `answer` is shown next to the administrative `decision`. Resolve `PENDING` to `AVAILABLE` for no additional rule, `PREFERENCE` for an avoidance charge or `BLOCK` for a mandatory prohibition. A block excludes any meeting occupying the period. |
| `eligibility` | One row per instructor–subject pair. Review `rank` and set the status to `APPROVED` or `REJECTED`. Approved pairs are eligible for automatic staffing. A row whose `response_id` is `MANUAL` is an administrative entry and takes precedence for that pair. |

Each current submitted period and response-based eligibility row carries the same `response_id` as the instructor's reception row. A new submission or edited response requires fresh decisions. Synchronizing after a response is deleted uses the remaining current submission, or records `NO_RESPONSE` if none remains. The optimizer checks active instructors and rejects unresolved decisions and stale response IDs. An explicitly assigned instructor with no response can be included only with `allow_no_response=1` and no availability entries. That exception authorizes their fixed courses only. If a duplicated subject is the sole capture error, the coordinator may confirm the retained highest-ranked request by setting `allow_duplicate_subjects=1` for that response. For other capture errors, collect a corrected submission.

## Try the synthetic input and solve

With `07-forms-intake.xlsx`, submit as instructor `I1`. Choose `S-END` at rank 1. On Monday, select **Available**, **Prefer to avoid**, **Unavailable** and **Available** for periods 1 through 4. Use the corresponding labels above in the Spanish form. Leave instructor `I2` without a submission for this exercise. The workbook assigns I2 to `OTHER` and enables the exception for a fixed course. It also includes manual ranks for the fixed courses `START` and `OTHER`.

After syncing, enter `AVAILABLE`, `PREFERENCE`, `BLOCK` and `AVAILABLE` in I1's four `decision` cells. Approve I1's `S-END` pair in `eligibility`. Choose **File → Download → Microsoft Excel (.xlsx)** in Google Sheets and save the file as `forms.xlsx`. Use **Validate** and then **Solve** in the desktop, or run the installed command from your activated environment.

```text
coursegrid-studio validate --input forms.xlsx
coursegrid-studio solve --input forms.xlsx --output runs/forms
```

The expected status is `OPTIMAL`, with `END` assigned to `I1` in Monday period 2 and total cost 3. The chart in `timetable.html` shows each instructor's meetings and `summary.json` reports the cost and audit.

## Use an existing Spanish questionnaire

Synchronize responses and complete the review in the questionnaire's current Google Sheets project. Export the reviewed workbook as `.xlsx` and open it directly in CourseGrid Studio. The scheduler accepts Spanish sheet names such as `cursos`, `maestros`, `disponibilidad`, `compatibilidad` and `recepcion`. It also accepts their Spanish review codes. Click **Validate** to check the exported workbook before solving.

## Files and local checks

- [`Intake.gs`](forms/Intake.gs) provides the two questionnaire languages, builds the form and links it to the workbook.
- [`Review.gs`](forms/Review.gs) selects current responses, generates revision identifiers, retains eligible review decisions and writes the staged data.
- [`appsscript.json`](forms/appsscript.json) declares the runtime and Google Sheets service.
- `tests/intake.test.cjs` uses simulated Google services to verify form creation, re-running setup, synchronization, edits and deletions. Run `node --test user-guide/forms/tests/intake.test.cjs` at the repository root with Node.js. Google Apps Script runs the deployed form independently of this local test dependency.

## Troubleshooting

Use a writable, new results directory. Run Validate first and resolve missing columns, unknown IDs and pending review decisions. For INFEASIBLE results, run Diagnose and inspect diagnostic.txt. UNKNOWN means no solution was found within the search limit; increase Seconds. On Linux, launch from a terminal to inspect errors and install the package through APT so system dependencies are resolved.

