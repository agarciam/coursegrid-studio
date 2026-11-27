# CourseGrid Studio user guide

[Project overview](../README.md)

CourseGrid Studio creates weekly course timetables. It assigns instructors, time slots and rooms, checks the result against the input rules, and exports Excel, CSV and HTML. Use an Excel workbook or a folder of CSV tables as input.



<a name="install-the-desktop-application"></a>

<a name="install-the-desktop-application"></a>
<a name="reinstall-the-desktop-application"></a>
<a name="uninstall-the-desktop-application"></a>

## Install, reinstall, or uninstall CourseGrid Studio

Download the [installer for your platform](../distribution/README.md). Both installers include Python and OR-Tools and generate timetables locally. Before reinstalling or uninstalling, save your inputs and results outside the installation folder and close the app.

| Action | Windows x64 | Ubuntu 24.04 LTS or Debian 13 (x64) |
| --- | --- | --- |
| Install | Run `CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe`. | From the download folder, run `sudo apt install ./coursegrid-studio_2.1.0_amd64.deb`. |
| Reinstall | Run the same installer again. | From the download folder, run `sudo apt install --reinstall ./coursegrid-studio_2.1.0_amd64.deb`. |
| Open | Select **CourseGrid Studio** from the Start menu. | Select **CourseGrid Studio** from the application menu or run `coursegrid-studio-gui`. |
| Uninstall | Go to **Settings → Apps → Installed apps → CourseGrid Studio → Uninstall**. | Run `sudo apt remove coursegrid-studio`. |

For installation from source, see the [development guide](../source/README.md#development-environment-link-2).

<a name="main-functionalities-validate-diagnose-and-solve"></a>
<a name="validate-diagnose-and-solve"></a>

## Solve your first timetable

The desktop app and command line accept an Excel workbook (`.xlsx`) or a folder of CSV tables. To try the desktop app, click **Excel** and open `01-start.xlsx`. You can find it in `user-guide/examples/` in the repository, through **CourseGrid Studio Example Files** on Windows, or in `/usr/share/coursegrid-studio/examples/` on Linux.

| Action | When to use it | What to expect |
| --- | --- | --- |
| <a name="validate"></a>**Validate** | Check your input after editing tables, IDs, calendar times, limits, or instructor review decisions. | `VALIDATED`, course and instructor counts, and any authorized review exceptions. No results folder is required. |
| <a name="diagnose"></a>**Diagnose** | Investigate possible conflicts involving fixed sessions, availability, clock breaks, rooms, daily limits, or capacity. | `DIAGNOSED`. Read `diagnostic.txt` for explanations or `summary.json` for structured findings. Scheduling conflicts may remain even if these checks pass. |
| <a name="solve"></a>**Solve** | Choose a writable **Results folder** and click **Solve** to assign instructors, periods, and rooms. | For `01-start.xlsx`, expect `OPTIMAL \| Objective: 0 \| Audit: passed`. Click **Open result** to view the timetable. |

**Diagnose** and **Solve** validate the input automatically. **Solve** uses OR-Tools CP-SAT to satisfy all hard rules and minimize the combined cost of subject assignments, time preferences, and instructor gaps.

<a name="solve-statuses"></a>

| Solve status | Meaning |
| --- | --- |
| `OPTIMAL` | The solver found a timetable and proved its cost is minimal. |
| `FEASIBLE` | The solver found a timetable. A lower-cost solution may exist. |
| `INFEASIBLE` | The solver proved that no timetable satisfies all hard rules. |
| `UNKNOWN` | The search ended without finding a timetable or proving infeasibility. |
| `MODEL_INVALID` | The solver rejected the model. |
| `CANCELLED` | The run stopped during model construction. For cancellation during search, check the report’s `cancelled` field. |

To stop a run, click **Cancel** or press **Ctrl+C** in the terminal. CourseGrid audits and exports any timetable already found. If none was found, the report includes diagnostic checks.

### Desktop options and controls

| Control | What it does |
| --- | --- |
| **Input**, **Excel**, **CSV folder** | Enter an input path or browse for a workbook or CSV folder. |
| **Results folder**, **Browse** | Choose a writable parent folder. By default, CourseGrid uses `runs` in its working directory and creates a new `run-<timestamp>` subfolder for each Diagnose or Solve run. |
| **Open result** | Opens `timetable.html` if a timetable is available, or `diagnostic.txt` otherwise. |
| **Clear** | Clears the displayed log. The run continues, and subsequent messages appear normally. Inputs, status, and saved results are preserved. |
| **Help** or **F1** | Opens the offline Quick Start guide. |
| **About** | Shows the version, design credit, and copyright. Select **View MIT License** to read the full license. |

The log shows the results folder, costs and bounds, idle periods, model size, and run timings.

<a name="understanding-seconds-workers-and-seed"></a>

### Search settings

These settings apply only to **Solve**.

| Desktop control | CLI option | Default | When to change it |
| --- | --- | --- | --- |
| **Seconds** | `--seconds N` | `60` | Set a positive, finite search limit. After `UNKNOWN` or `FEASIBLE`, try `300` to give the solver more time to find or improve a timetable or prove optimality. Loading, model construction, auditing, and export take additional time. |
| **Workers** | `--workers N` | `1` | Choose an integer from `1` to `128`. One worker is useful for repeatable comparisons. Try `4` or `8` if CPU and memory permit. Parallel search can change the result, and speed gains vary by input. |
| **Seed** | `--seed N` | `42` | Choose an integer from `0` to `2147483647`. Changing the seed explores a different search path. Keep it fixed when comparing other settings. |

### First feasible timetable

For an initial workable schedule, select **First feasible timetable** or add `--first` to `solve`. This option is off by default. When enabled, the search stops at the first timetable that satisfies all hard rules. A longer search may yield lower costs.

The time limit still applies. Check the [solve status](#solve-statuses): `UNKNOWN` is possible if time runs out before a solution is found, and `OPTIMAL` is possible if the solver proves optimality immediately.

### Model encoding

The desktop always uses `grouped`. On the command line, `solve` accepts either encoding.

| Encoding | How it represents sessions |
| --- | --- |
| `grouped` (default) | Sessions of the same course share placement choices when their requirements match. Different fixed requirements keep sessions separate. Grouping can reduce the number of variables, and exported timetables retain individual session numbers. |
| `labelled` | Each session has its own placement variables. Use this encoding to compare model size and search performance. |

Both encodings enforce the same rules and minimize the same objective. Either can be faster, and time-limited runs can return different timetables or objective values. For a controlled comparison, change only the encoding. Use the same input, time limit, seed, one worker, first-feasible setting, and software version. Save each run in a separate results directory. Machine performance can still affect time-limited results.

### Command-line interface (CLI)

Run the examples below from the repository root with `coursegrid-studio` on your `PATH`. For a source installation, activate the project’s virtual environment first. For an installed copy, substitute the path to your workbook. Quote paths that contain spaces.

Commands and options use English. Workbooks and questionnaires can use English or Spanish.

#### Run a command

```bash
coursegrid-studio validate --input user-guide/examples/01-start.xlsx
coursegrid-studio diagnose --input user-guide/examples/01-start.xlsx --output runs/diagnosis
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/optimized
```

All three commands require `--input`. For `diagnose` and `solve`, `--output` defaults to `output`. Choose a new directory for each run. Existing output directories are rejected.

To change the search settings, add options to `solve`. This example allows five minutes of search with four workers and seed `7`:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx \
  --output runs/start-300s --seconds 300 --workers 4 --seed 7
```

<a name="compact-solve-syntax"></a>

You may omit `solve` when the command starts with input or search options. For example, this command stops at the first feasible timetable:

```bash
coursegrid-studio --input user-guide/examples/01-start.xlsx --output runs/first --first
```

`validate` and `diagnose` require their command names. Running `coursegrid-studio` alone produces a usage error. Use `--help` or `-h` for command help, `coursegrid-studio solve --help` for Solve options, and `coursegrid-studio --version` for the installed version.

#### Generate examples and templates

```bash
coursegrid-studio examples generated-examples
```

Pass a new directory name directly after `examples`. The command generates examples 01–05, a CSV version of example 01, and two templates with the same runnable starting case: `template.xlsx` in English and `template_spanish.xlsx` in Spanish. Forms setup adds review sheets when needed. The paired workbook for example 06 is supplied separately. See the [example and template catalog](#complete-example-and-template-catalog-link-2) for expected results.

### Results and input rules

| File | Contents |
| --- | --- |
| `summary.json` | Run status, review exceptions, and diagnostic or solver results. Solve reports include the objective and best bound when available. |
| `manifest.json` | Input SHA-256 hash, software environment, operation, options, and status. |
| `diagnostic.txt` | Explanations from Diagnose or from a Solve run that produced no timetable. |
| `timetable.xlsx`, `timetable.csv`, `timetable.html` | The audited timetable in Excel, CSV, and printable HTML formats. |
| `assignments.csv` | The instructor assigned to each course when a timetable is available. |

To prepare your own input, [choose a template](#choose-a-template-link-2) and consult the [input reference](#input-reference) for columns and scheduling rules. To collect instructor responses, follow the [Google Forms guide](#create-a-google-form-for-instructor-intake-link-2).

<a name="input-reference"></a>
<a name="input-reference-link-2"></a>
<a name="input-reference-link-3"></a>
<a name="input-reference-link-4"></a>

## Input reference

Start with an [English or Spanish template](#choose-a-template-link-3) or the [first example](examples/01-start.xlsx). CourseGrid Studio accepts either format:

- **Excel workbook.** Use one worksheet per table. Name each worksheet after its table, such as `courses`.
- **CSV folder.** Keep all tables in one folder. Save each as a comma-separated UTF-8 file named after the table, such as `courses.csv`.

Use the same ID wherever an item appears. In Excel, format ID and period-range cells as **Text** before entering values. This preserves leading zeros in IDs such as `001` and prevents Excel from converting ranges such as `2-4` into dates. Columns can appear in any order. Display names are optional and default to the ID.

For supported Spanish names and values, see [Appendix: Spanish input equivalents](#appendix-spanish-input-equivalents).

### How the tables describe a teaching offer

A **subject** is what you teach. A **course** is one offering of that subject to one student group. Each course has a weekly number of **sessions**, and each session occupies one or more **periods**. For example, two one-period sessions are separate meetings, even if they run back to back. One two-period session is a single meeting that must run continuously.

Prepare the calendar first, then enter instructors, groups, rooms, and courses. Once those IDs exist, use them to specify staffing, restrictions, and preferences. If you collect questionnaire responses, complete the review before solving.

<a name="core-tables"></a>

### Core tables

| Table | Required columns | Optional columns and rules |
| --- | --- | --- |
| `days` | `day` | Leave `order` blank for every day to use row order, or give each day a distinct order number. |
| `periods` | `period`, `start`, `end` | Number periods from `1` without gaps. Use equal-length periods and `HH:MM` clock times. A break may separate two numbered periods. |
| `instructors` | `id` | `name`, `min_weekly`, `max_weekly`, `max_daily`, `active`, `gap_penalty`, `allow_no_response`. Defaults are given below. |
| `groups` | `id`, `size` | `name`, `max_daily`. A group is a cohort that attends its courses together. |
| `rooms` | `id`, `capacity`, `type` | `name`. Use consistent room types, such as `lab` or `classroom`. |
| `courses` | `id`, `group`, `sessions`, `duration` | `name`, `subject`, `instructor`, `room_type`, `distinct_days`, `max_daily`, `consecutive`, `min_block`. |

**Loads and resources.** Enter `sessions` as meetings per week and `duration` as periods per meeting. Teaching loads count occupied periods, so two sessions of duration `2` contribute four periods per week. For instructors, groups, and courses, `max_daily` defaults to the number of periods in a day. Instructor `min_weekly` defaults to `0` and `max_weekly` to the total number of weekly slots.

An instructor, group, or room can participate in only one meeting at a time. Each room must fit the group and match the course’s `room_type`, which defaults to `*` for any type. A multi-period session must also be continuous in clock time: if period 2 ends at `10:00` and period 3 starts at `11:00`, a session cannot span them.

**Instructor options.** `active` defaults to `1`. Set it to `0` to exclude an instructor from both open and fixed staffing. `allow_no_response` defaults to `0`. If you enable it, the reviewed-intake exception requirements still apply. Use `0` or `1` for switches.

**Course rules.** Fill in `instructor` to assign that instructor to the course. If `subject` is blank for a fixed assignment, CourseGrid uses the course ID as the subject. For open staffing, leave `instructor` blank and enter a `subject` with at least one approved instructor.

| Course field | Effect |
| --- | --- |
| `distinct_days` | Set to `1` to allow at most one session of this course per day. Default `0`. |
| `max_daily` | Limits the total periods this course may occupy in one day. A two-period session counts as two. |
| `consecutive` | Set to `1` to require all sessions of this course on the same day to form one uninterrupted block in one room. Default `0`. |
| `min_block` | A positive value requires the same uninterrupted, single-room block and sets its minimum length in periods. Days without a meeting are allowed. Default `0`. |

### Staffing, hard blocks and preferences

| Table | Columns | Use |
| --- | --- | --- |
| `subjects` | `id`, `name`, `semester` | Optional catalog. If supplied, it must include every subject referenced in `courses` or `eligibility`. If omitted, CourseGrid uses the subject IDs from `courses`. |
| `eligibility` | `instructor`, `subject`, `rank`, `status`, `experience`, `response_id` | Records instructor–subject pairs. In direct input, a blank `status` defaults to `APPROVED`. `experience` accepts `YES`, `NO`, or `UNDECLARED` and has no effect on assignment cost. |
| `blocks` | `entity`, `id`, `day`, `period` | Forbids a placement that occupies any matching period. Day and period selectors also accept inclusive ranges such as `Mon-Wed` and `2-4`. |
| `fixed` | `course`, `session`, `day`, `period`, `room` | Requires a start `period`. Enter a session number from `1` through the course’s session count, or `*` for every session. A blank day or `*` allows any day. A blank room allows any eligible room. Wildcard and numbered rules both apply when they match the same session. |
| `preferences` | `entity`, `id`, `day`, `period`, `penalty` | Adds an avoidance penalty from `0` to `1000` for each matching occupied period. Use individual days and periods or `*`. |
| `settings` | `key`, `value` | Sets `subject_weight` (default `1`), `time_weight` (default `1`), or `avoidance_penalty` (default `3`). Each accepts an integer from `0` to `1000`. Omitted keys keep their defaults. |

For `blocks` and `preferences`, use `entity=global` with `id=*` to cover everyone, or specify an `instructor`, `group`, `course`, or `room` and its ID. A blank `day` or `period` has the same effect as `*`. A block on period `3` rules out any meeting that occupies it, including a two-period meeting that starts in period `2`.

#### Subject preference rank

In `eligibility`, `rank` records an instructor’s preference for a subject. Enter an integer from `1` (highest preference) through `6`. Each assigned course contributes `rank - 1` to `subject_cost`, regardless of how many sessions it has. For example, a rank of `3` costs `2` per course, or `4` toward the objective when `subject_weight=2`.

| Staffing decision | How CourseGrid uses eligibility and rank |
| --- | --- |
| **Open assignment** | Only approved pairs are eligible. The solver may choose a lower-ranked instructor to satisfy a hard rule or improve the total objective. |
| **Fixed assignment with an eligibility row** | The course assignment authorizes the pair for that course, even if its status is `REJECTED`. CourseGrid uses the recorded rank. |
| **Fixed assignment without an eligibility row** | The assignment has a staffing cost of `5`. |

A **blank rank in an existing row** defaults to `1`, giving a cost of `0`. Both questionnaires offer up to five subject choices and assign ranks `1`–`5` in choice order. Rank `6` is available for direct input. Review the captured ranks and approval decisions before solving.

#### Time avoidance, gaps, and the total objective

CourseGrid minimizes the following cost across feasible timetables:

```text
subject_weight × subject_cost + time_weight × time_cost + gap_cost
```

- **Subject cost** counts the rank penalty once per assigned course.
- **Time cost** adds all matching avoidance penalties for each occupied period. A two-period Wednesday meeting costs `4` if each period has a penalty of `2`. In reviewed `availability`, `PREFERENCE` adds `avoidance_penalty` for that instructor, day, and period. `AVAILABLE` adds no charge. `BLOCK` prohibits the placement.
- **Gap cost** counts each instructor’s idle periods and multiplies that count by the instructor’s `gap_penalty` (integer `0`–`1000`, default `0`). An idle period is an unoccupied numbered period between the instructor’s first and last meetings on the same day. For example, teaching in periods `2` and `4` leaves one idle period, even if period `3` is blocked. Unnumbered clock breaks add no idle periods.

Moving a meeting to a less-preferred time can improve the objective if the gap cost saved exceeds the added weighted time cost. Setting a weight to `0` removes that cost’s influence while all hard rules still apply. An instructor with `gap_penalty=0` still has an idle-period count.

`summary.json` reports the raw costs, weights, idle-period count, and final objective. The audit recalculates these values from the timetable.

#### Empty sheets and combined rules

Keep the headers on any optional sheet you include. Header-only `blocks` and `preferences` sheets add no explicit rules, and a header-only `settings` sheet uses the defaults. Omit `subjects` unless you can supply the required catalog.

Include `reception` and `availability` when using reviewed intake. Their presence enables review checks even if the sheets contain only headers, so missing responses or unresolved decisions can prevent validation. For direct input, use a template without adding review sheets.

Explicit blocks and reviewed `BLOCK` decisions both apply. At an allowed time, matching explicit and reviewed avoidance penalties add together. Fixed assignments and placements must still satisfy the applicable review requirements, teaching loads, room capacity and type, availability for the full session, and clock continuity.

<a name="create-a-google-form-for-instructor-intake"></a>
<a name="create-a-google-form-for-instructor-intake-link-2"></a>
<a name="create-a-google-form-for-instructor-intake-link-3"></a>

## Create a Google Form for instructor intake (optional)

Use a Google Form to collect instructors’ availability and subject requests. Review their responses in the linked administrative Google Sheet, then export the workbook to CourseGrid Studio.

### Administrative workbook and worksheet requirements

The **administrative spreadsheet** is the Google Sheets document that contains your teaching offer. Open Apps Script from this spreadsheet so the scripts can access its tables and add the **CourseGrid Studio** menu.

<a name="choose-a-template"></a>
<a name="choose-a-template-link-2"></a>
<a name="choose-a-template-link-3"></a>
<a name="choose-a-template-link-4"></a>
<a name="choose-a-template-link-5"></a>

### Choose a template

Both templates contain the same sample offer and validate without edits. Either works with an English or Spanish questionnaire.

| Template | Contents |
| --- | --- |
| [template.xlsx](examples/template.xlsx) | English worksheet names and column headers. |
| [template_spanish.xlsx](examples/template_spanish.xlsx) | Spanish worksheet names and column headers. Sample IDs, day labels, room types, numeric defaults, and wildcards match the English template. |

Keep the sample data for the [questionnaire trial](#questionnaire-trial-with-the-shared-template). For a real offer, replace it with your department’s data.

| Worksheets | What to prepare |
| --- | --- |
| `days`, `periods`, `instructors`, `groups`, `rooms`, `courses` | Populate all six before scheduling. See [Core tables](#core-tables) for their columns. |
| `subjects` | Optional catalog. Give each subject a unique, nonempty `id`. `name` and `semester` are optional. If you omit the catalog, setup reads `courses.subject` and uses the course ID when the subject is blank. |
| `reception`, `availability`, `eligibility` | Setup creates missing review sheets and initializes empty ones. If a sheet already contains data, it must have the complete header set shown below. Column order may vary, and Spanish headers are accepted. |
| `blocks`, `fixed`, `preferences`, `settings` | Keep any optional rules and weights your offer uses. Form setup leaves these sheets to the coordinator. See the [input reference](#input-reference-link-2). |
| Raw form-response tab | Google Forms creates this tab when it links the form. Keep it separate from `reception`. |

**Form setup reads a subset of the scheduling data.** It uses `instructors` (`id`, optionally `name` and `active`), `days` (`day`, optionally `order`), `periods` (`period`, `start`, `end`), and either `subjects` or `courses`. Validate the exported workbook in CourseGrid Studio to check the complete offer.

If you prepare review sheets manually, use these exact header sets or their supported Spanish equivalents. Extra columns are not supported.

| Review sheet | Required Apps Script headers |
| --- | --- |
| `reception` | `instructor`, `status`, `response_id`, `date`, `detail`, `allow_duplicate_subjects`, `errors` |
| `availability` | `instructor`, `day`, `period`, `decision`, `response_id`, `answer` |
| `eligibility` | `instructor`, `subject`, `rank`, `status`, `experience`, `response_id` |

<a name="set-up-the-questionnaire"></a>

### Set up the questionnaire

1. **Import the workbook.** Open a **new, blank** Google Sheet and choose **File → Import → Upload**. Select your workbook and choose **Replace spreadsheet** to import all tabs into the blank document. If you opened the Excel workbook directly from Drive, choose **File → Save as Google Sheets** instead.
2. **Check the offer.** Confirm that the spreadsheet contains the intended instructors, calendar, and subjects. Use consistent IDs and enter period times in `HH:MM` format.
3. **Add the scripts.** From that spreadsheet, choose **Extensions → Apps Script** and name the project `CourseGrid Studio`. In **Editor**, create two script files named `Intake` and `Review`. Paste the contents of [Intake.gs](forms/Intake.gs) and [Review.gs](forms/Review.gs) into the corresponding files. The editor adds `.gs` automatically. If the files already exist, replace their contents to avoid duplicate functions.
4. **Enable the Sheets service once.** In **Editor → Services**, click **+**, select **Google Sheets API**, choose version `v4` with identifier `Sheets`, and click **Add**. Skip this step if `Sheets` is already listed. Setup uses the service to apply review dropdowns, and synchronization uses it to update the review sheets together.
5. **Choose the questionnaire language.** In the Apps Script function selector, choose `setupIntake` for English or `setupIntakeSpanish` for Spanish. Click **Run** and authorize access to Google Forms and Google Sheets. This choice sets the questionnaire and review dropdown language for either template. The administrative menu remains in English.
6. **Publish and test.** Open the form’s edit link from the execution log, check respondent access, and publish the form. Open the respondent link and submit a [trial response](#questionnaire-trial-with-the-shared-template-link-2). Return to the administrative spreadsheet and reload it. The **CourseGrid Studio** menu appears in the top menu bar. Use **Show form links** to retrieve the links later.

Google references: [Import or convert an Excel file](https://support.google.com/docs/answer/9331167?hl=en) · [Enable a service](https://developers.google.com/apps-script/guides/services/advanced) · [Authorize a script](https://developers.google.com/apps-script/guides/services/authorization) · [How the menu appears on open](https://developers.google.com/apps-script/guides/triggers#onopene)

### Questions generated by the script

| Form item | What the instructor enters |
| --- | --- |
| Instructor | Selects their ID from the required dropdown. It lists active instructors and displays names when available. |
| Availability | Answers one required grid per day. Each row shows a period and its start and end times. |
| Subject requests | Selects up to five different subjects in preference order. The first choice receives rank `1`, the fifth rank `5`. |
| Teaching experience | Optionally records experience for each requested subject. English choices are `YES`, `NO`, and `UNDECLARED`. Spanish choices are `Sí, la he impartido`, `No la he impartido`, and `Sin declarar`. Both versions store `YES`, `NO`, or `UNDECLARED`. |
| Notes | Optionally leaves comments for the coordinator. Read them in the raw form-response tab. |

Availability answers are stored in English for both questionnaire languages. The coordinator records the scheduling decision separately during review.

| English answer | Spanish answer | Stored `availability.answer` |
| --- | --- | --- |
| Available | Disponible | `Available` |
| Prefer to avoid | Prefiero evitarlo | `Prefer to avoid` |
| Unavailable | No disponible | `Unavailable` |

**Updating an existing questionnaire.** Rerun its original setup function to refresh instructor and subject choices and reapply dropdowns to existing and future review rows. When updating the scripts, replace both files first, rerun setup, then choose **Sync responses**. Keep the document properties, linked form, raw responses, and review sheets. Use a new intake workbook when changing the calendar or questionnaire language because the workbook stores the language, question IDs, and period grid.

<a name="review-the-responses"></a>
<a name="review-the-responses-link-2"></a>
<a name="review-the-responses-link-3"></a>
<a name="review-the-responses-link-4"></a>

### Review the responses

In the **administrative Google Sheet**, choose **CourseGrid Studio → Sync responses**. Including `reception` or `availability` enables reviewed intake. Review the tabs below in order before exporting.

<a name="reviewed-intake"></a>
<a name="reviewed-intake-link-2"></a>

| Worksheet | What to review | Ready for export when |
| --- | --- | --- |
| 1. `reception` | Check each active instructor. `OK` means capture checks passed. For `ERROR`, read `errors`. For `NO_RESPONSE`, request a submission or check the exception below. Use `detail` for coordinator notes. | Each active instructor has a current `OK` response or meets one of the two exceptions below. |
| 2. `availability` | Compare each answer with scheduling needs and set `decision` for that instructor, day, and period. | Every instructor with a current response has a final decision for every day and period. Each row carries the current `response_id`. |
| 3. `eligibility` | Check the subject and rank, then set `status` for the instructor–subject pair. Each row must carry the current `response_id` or `MANUAL`. | Every open course has at least one approved, active instructor with a current response. Only a pair explicitly fixed in `courses` may remain pending. Fixed assignments must still meet availability, load, and placement rules. |

**Review dropdowns.** Both fields start at `PENDING` / `PENDIENTE`. Choose a value according to its scheduling effect.

| Field | English | Spanish | Effect |
| --- | --- | --- | --- |
| `availability.decision` | `AVAILABLE` | `DISPONIBLE` | Allows teaching with no penalty from this decision. |
| | `PREFERENCE` | `PREFERENCIA` | Allows teaching with the configured avoidance penalty. |
| | `BLOCK` | `BLOQUEO` | Prohibits teaching in that period. |
| `eligibility.status` | `APPROVED` | `APROBADO` | Makes the pair eligible for open staffing. |
| | `REJECTED` | `RECHAZADO` | Excludes the pair from open staffing. |

<a name="where-to-set-allow_duplicate_subjects"></a>
<a name="where-to-set-allow_duplicate_subjects-link-2"></a>

**Review exceptions**

| Exception | When and how to apply it |
| --- | --- |
| Duplicate subject requests | Use `allow_duplicate_subjects` on the instructor’s **current response row** in `reception` (column F by default). Blank or `0` leaves duplicates as capture errors. Set `1` only when duplicates are the **only** errors. The first, highest-ranked occurrence of each subject is retained. Use the same field for manual workbook or CSV input. |
| No response | The instructor may teach only explicitly assigned courses. Set `instructors.allow_no_response` to `1`, fix at least one course to the instructor, and leave `availability` free of rows for that instructor. In `reception`, either omit the instructor’s row or use `NO_RESPONSE` with a blank `response_id`. |

**When you sync again.** Unchanged responses keep their decisions. New or edited responses start pending, and deleted or superseded responses leave the current review tables. Repeated setup and synchronization preserve `MANUAL` eligibility pairs without duplicating records. Leave generated IDs, dates, reception statuses and errors, answers, ranks, and experience under script control.

Spanish workflows also accept existing English decisions. For CSV or manual entry, see the [input reference](#input-reference-link-3) and [Spanish equivalents](#appendix-spanish-input-equivalents-link-2).

<a name="export-the-reviewed-input"></a>

### Export the reviewed input

1. After completing the [reviewed-intake checks](#reviewed-intake-link-2), choose **File → Download → Microsoft Excel (.xlsx)** in Google Sheets. Export the whole workbook so the review sheets and current response IDs stay together.
2. In CourseGrid Studio, click **Excel**, open the downloaded workbook, and click **Validate**. If validation reports errors, correct them in the administrative Google Sheet, download a fresh copy, and validate again.
3. When the status is `VALIDATED`, choose a writable **Results folder** and click **Solve**. Check the solver status, objective value, and audit result.

<a name="complete-example-and-template-catalog"></a>
<a name="complete-example-and-template-catalog-link-2"></a>
<a name="complete-example-and-template-catalog-link-3"></a>

## Complete example and template catalog

All files in [examples/](examples/) use synthetic data. The experiment runner covers the Excel workbooks numbered 01–05. The CSV example, workbook 06, and both templates can be run separately.

| Input | What it demonstrates |
| --- | --- |
| [01-start.xlsx](examples/01-start.xlsx) | Choose an instructor and meeting time using subject ranks and time preferences. |
| [01-start-csv/](examples/01-start-csv/) | Run the same offer from CSV tables. |
| [02-resources.xlsx](examples/02-resources.xlsx) | Combine room capacity, teaching loads, fixed starts, and consecutive sessions. |
| [03-gap-off.xlsx](examples/03-gap-off.xlsx) | Count instructor gaps with no charge for idle periods. |
| [04-gap-on.xlsx](examples/04-gap-on.xlsx) | Compare the cost of an avoided time slot with the cost of instructor gaps. |
| [05-infeasible.xlsx](examples/05-infeasible.xlsx) | Diagnose a conflict between a fixed session and instructor availability. |
| [06-paired-offer.xlsx](examples/06-paired-offer.xlsx) | Compare grouped and labelled encodings on the same offer. |
| [template.xlsx](examples/template.xlsx) | Start with English worksheet names and headers. |
| [template_spanish.xlsx](examples/template_spanish.xlsx) | Start with Spanish worksheet names and headers for the same sample offer. |

**Running the examples.** In the desktop app, open a workbook with **Excel** or a CSV directory with **CSV folder**, then click **Validate** and **Solve**. Run the commands below from the repository root and use a new output directory each time. Read `summary.json` for status, costs, and audit results. Open `timetable.xlsx` or `timetable.html` to inspect the schedule.

### 01: Staffing and time preferences

`INTRO` needs one Monday period to teach subject `S1` to group `G1` (16 students) in classroom `R1` (capacity 24). The solver can choose either instructor and either period, 08:00–09:00 or 09:00–10:00.

| Instructor | Rank for `S1` | Staffing cost after weighting | Time preference |
| --- | ---: | ---: | --- |
| `I1` | 1 | 0 | Penalty of 3 in period 1 |
| `I2` | 2 | 2 | No time penalty |

With `subject_weight=2`, assigning `I1` to period 2 avoids both costs. The Excel and CSV inputs represent the same offer and should both return `OPTIMAL`, objective `0`, with a passed audit.

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx \
  --output experiments/output/start-excel
coursegrid-studio solve --input user-guide/examples/01-start-csv \
  --output experiments/output/start-csv
```

### 02: Resources, fixed rules, and clock breaks

The calendar runs Monday through Wednesday. Periods 1–2 run from 08:00 to 10:00 and periods 3–4 from 11:00 to 13:00. A two-period meeting must fit entirely on one side of the break. Group `G1` has 18 students and may attend at most two periods per day.

| Course | Rules that determine its placement | Expected timetable |
| --- | --- | --- |
| `LAB` | Two two-period lab sessions must start in period 1 on different days. Session 2 is fixed to Wednesday in `L1`. Tuesday periods 1–2 are blocked. `L1` seats 24, while `L2` seats 12 and is blocked throughout. `I2` must teach exactly four periods per week. | `I2` teaches in `L1` on Monday and Wednesday, periods 1–2. |
| `WORK` | `I1` is assigned two one-period sessions. `consecutive=1`, `min_block=2`, and `max_daily=2` require a single two-period block in one room. The first session is fixed to Tuesday period 3 in classroom `R1`. | `I1` teaches in `R1` on Tuesday, periods 3–4. |

**Expected result:** `OPTIMAL`, objective `5`, no idle periods, and a passed audit. The objective combines a subject cost of `1` with a time cost of `4`: the compulsory Wednesday lab occupies two periods at a penalty of `2` each.

```bash
coursegrid-studio solve --input user-guide/examples/02-resources.xlsx \
  --output experiments/output/resources
```

### 03 and 04: Reviewed availability and instructor gaps

These workbooks differ in one cell: `instructors!H2`, the `gap_penalty` for `I1`. Both use four Monday periods (08:00–12:00), two instructors, two groups, and two classrooms.

`I1` teaches `START` in period 1 and is the only approved instructor for `END`. The current response, `REV1`, records `AVAILABLE`, `PREFERENCE`, `BLOCK`, and `AVAILABLE` for periods 1–4. Placing `END` in period 2 costs `3` and leaves no gap. Placing it in period 4 avoids the time charge but leaves two idle periods, including blocked period 3.

| Example | Gap penalty | Cost of `END` in period 2 | Cost of `END` in period 4 | Optimal placement |
| --- | ---: | ---: | ---: | --- |
| 03 | 0 | 3 | 2 × 0 = 0 | Period 4, objective `0`, two idle periods |
| 04 | 5 | 3 | 2 × 5 = 10 | Period 2, objective `3`, no idle periods |

Both runs should return `OPTIMAL` with zero staffing cost and a passed audit. Compare `time_cost`, `idle_periods`, and `gap_cost` in `summary.json`.

Two other input details are shared. First, `I2` has `allow_no_response=1` and is explicitly assigned to `OTHER` in period 4. That assignment authorizes `OTHER` despite its rejected eligibility row and gives `I2` no eligibility for `END`. Second, `blocks`, `preferences`, and `settings` contain only headers, so reviewed availability and default weights apply.

```bash
coursegrid-studio solve --input user-guide/examples/03-gap-off.xlsx \
  --output experiments/output/gap-off
coursegrid-studio solve --input user-guide/examples/04-gap-on.xlsx \
  --output experiments/output/gap-on
```

### 05: Diagnose an infeasible timetable

Example 05 adds one conflict to example 04. `END` is fixed to period 3, when its only eligible instructor, `I1`, has a `BLOCK` decision.

| Operation | Expected result |
| --- | --- |
| **Validate** | Succeeds because the workbook structure and references are valid. |
| **Diagnose** | Identifies the placement conflict in `diagnostic.txt` and `summary.json`. |
| **Solve** | Returns `INFEASIBLE` and writes the reports. No timetable is exported. |

```bash
coursegrid-studio validate --input user-guide/examples/05-infeasible.xlsx
coursegrid-studio diagnose --input user-guide/examples/05-infeasible.xlsx \
  --output experiments/output/infeasible-diagnosis
coursegrid-studio solve --input user-guide/examples/05-infeasible.xlsx \
  --output experiments/output/infeasible-solve
```

### 06: Compare grouped and labelled encodings

The paired offer contains 32 one-period meetings across five days, with eight periods per day from 07:00 to 15:00.

| Component | Configuration |
| --- | --- |
| Courses | Eight courses with four sessions each and open staffing for `S-LAB` and `S-LEC`. Each course allows up to two periods per day and requires consecutive sessions on each occupied day. |
| Instructors | Four instructors, each with exactly eight weekly periods and at most four per day. |
| Groups and rooms | Four groups of 20 students, each limited to six periods per day. One classroom and one laboratory are available. |
| Placement rules | 16 instructor block rows, 40 preference rows, and two fixed sessions per course. |

Run both encodings with the same two-second limit, one worker, and seed `42`. The reference models contain **1,214 grouped placement variables** and **2,366 labelled placement variables**.

```bash
coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx \
  --output experiments/output/paired-example-grouped \
  --encoding grouped --seconds 2 --workers 1 --seed 42

coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx \
  --output experiments/output/paired-example-labelled \
  --encoding labelled --seconds 2 --workers 1 --seed 42
```

**Reference optimum:** objective `7`, comprising subject cost `4`, time cost `3`, and gap cost `0`, with a passed audit. A two-second run may return `FEASIBLE` or `UNKNOWN`. Compare the status and objective bound from each run. The two encodings can produce different timetables with the same objective. See the [experiment design](../experiments/README.md#experiment-c-the-distributed-paired-offer) for the comparison with the factorial benchmark.

<a name="questionnaire-trial-with-the-shared-template"></a>
<a name="questionnaire-trial-with-the-shared-template-link-2"></a>

### Questionnaire trial with the shared template

Use a fresh copy of either [template](#choose-a-template-link-5). Both contain the following case, ready to run. Unlisted optional cells are blank.

| Worksheet | Trial data |
| --- | --- |
| `days` | `Mon`, order `1` |
| `periods` | Period `1` from 08:00 to 09:00 and period `2` from 09:00 to 10:00 |
| `instructors` | `I1` |
| `groups` | `G1`, size `16` |
| `rooms` | `R1`, capacity `24`, type `classroom` |
| `courses` | `INTRO`, group `G1`, subject `S1`, fixed instructor `I1`, one session of one period |

#### Compare direct and reviewed input

1. **Solve the template directly.** The six-sheet workbook has a fixed instructor and no `eligibility` row for `I1` and `S1`. The fallback staffing cost is `5`, giving an objective of `5`. To try open staffing instead, clear `courses.instructor` and add the approved instructor–subject pairs to `eligibility`.

   ```bash
   coursegrid-studio validate --input user-guide/examples/template.xlsx
   coursegrid-studio solve --input user-guide/examples/template.xlsx \
     --output experiments/output/template-direct
   ```

2. **Submit a questionnaire response.** Follow the [setup, review, and export procedure](#set-up-the-questionnaire). Respond as `I1`, choose `S1` first, and select **Available** in both periods (**Disponible** in Spanish).

3. **Review and solve.** After synchronization, select `AVAILABLE` / `DISPONIBLE` for both periods and `APPROVED` / `APROBADO` for the `I1`–`S1` pair. Export, validate, and solve the reviewed workbook.

**Expected reviewed result:** `OPTIMAL`, objective `0`, and a passed audit. `I1` teaches `INTRO` in `R1` in either period. The recorded rank of `1` replaces the fallback staffing cost of `5` with a cost of `0`.

#### Check the live questionnaire

Local Node tests simulate Google services. Use Google Sheets and Forms to check authorization, publishing, response collection, and the following behaviors:

- **Language.** Repeat the trial in English and Spanish, including Spanish setup on the English template. Equivalent reviewed responses should produce the same scheduling inputs and expected result.
- **Repeated setup and synchronization.** Sync twice and rerun setup. Current records should appear once, with completed review decisions preserved.
- **Text IDs.** In a separate trial copy, use an instructor ID such as `001` consistently and format it as text. Confirm that the exported workbook retains the leading zeros.
- **Response changes.** Edit the response and sync again. Its review decisions should reset. Delete the response and sync once more to confirm `NO_RESPONSE`.

### Shared template and example regeneration

To generate workbooks 01–05, the CSV version of 01, and both templates, run:

```bash
coursegrid-studio examples experiments/output/regenerated-examples
```

Choose a new destination. Keep the supplied `06-paired-offer.xlsx` separately when regenerating examples. The installers bundle the full `user-guide/examples/` directory, including workbook 06. The distribution has no public example 08. For benchmark commands and outputs, see the [experiment README](../experiments/README.md).

## Troubleshooting

| Issue | What to do |
| --- | --- |
| Validation fails | Run **Validate** and use its messages to correct missing columns, unknown IDs, or pending review decisions. |
| CourseGrid cannot write results | In the desktop app, choose a writable parent folder. On the command line, give `--output` a new directory name under a writable parent. |
| `INFEASIBLE` | Run **Diagnose** and open `diagnostic.txt` to look for conflicting rules. |
| `UNKNOWN` | The search ended without finding a timetable or proving infeasibility. Increase **Seconds** and run **Solve** again. |
| The Linux app fails to start | Launch it from a terminal to see the error message. If dependencies are missing, install the `.deb` through APT so it can resolve them. |

### Desktop report details

| Operation | What the report shows |
| --- | --- |
| **Validate** | Course and instructor counts, plus any authorized review exceptions. |
| **Diagnose** | The number of findings and a message explaining each one. |
| **Solve** | Objective value, best bound, audit outcome, cost breakdown, model size, and timings. |

The report shows subject and time costs **before weighting**. For the calculation, see [Time avoidance, gaps, and the total objective](#time-avoidance-gaps-and-the-total-objective). An omitted field means its value is unavailable. For example, a run that finds no timetable has no objective value to report. Timings vary by machine.

A cancellation request appears separately from the solver status. If the solver found a timetable before it stopped, check the audit outcome and saved results.

<a name="appendix-spanish-input-equivalents"></a>
<a name="appendix-spanish-input-equivalents-link-2"></a>

## Appendix: Spanish input equivalents

The [Spanish template](examples/template_spanish.xlsx) provides the core worksheet names and column headers. Keep IDs, day labels, and room types consistent wherever they appear. The Excel template contains no dropdowns. Questionnaire setup adds the review dropdowns in Google Sheets. See [Review the responses](#review-the-responses-link-3).

For optional tables, you can use the English names and headers in the [input reference](#input-reference-link-4). On desktop import, Spanish column headers require a Spanish worksheet name or CSV filename stem. The Spanish values below work with either English or Spanish table names. Match spelling and capitalization exactly, and use each table or column only once.

| Field | Accepted values for manual entry |
| --- | --- |
| `entity` in `blocks` or `preferences` | `maestro` → `instructor`, `grupo` → `group`, `curso` → `course`, `salon` → `room` |
| `experience` in `eligibility` | `SI` → `YES`, `NO_DECLARADA` → `UNDECLARED`. Use `SI` without an accent. Both languages use `NO`. |
| `key` in `settings` | `peso_materias` → `subject_weight`, `peso_horario` → `time_weight`, `penalizacion_evitar` → `avoidance_penalty` |

---

CourseGrid Studio was developed by Andrés García. For licensing and citation information, see the [project repository](https://github.com/agarciam/coursegrid-studio).
