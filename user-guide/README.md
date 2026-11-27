# CourseGrid Studio user guide

[Project overview](../README.md)

CourseGrid Studio creates weekly course timetables. It assigns instructors, time slots and rooms, checks the result against the input rules, and exports Excel, CSV and HTML. Use an Excel workbook or a folder of CSV tables as input.



<a name="install-the-desktop-application"></a>

## Install the desktop application

Download the installer for your platform from [distribution](../distribution/README.md). Both installers include the Python runtime and OR-Tools. Timetable generation runs locally.

| Platform | Installation |
| --- | --- |
| Windows x64 | Run `CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe`. Open **CourseGrid Studio** from the Start menu. |
| Ubuntu 24.04 LTS or Debian 13, x64 | From the download folder run `sudo apt install ./coursegrid-studio_2.1.0_amd64.deb`. Open **CourseGrid Studio** from the application menu or run `coursegrid-studio-gui`. |



<a name="reinstall-the-desktop-application"></a>

## Reinstall the desktop application

Close CourseGrid Studio and save edited inputs and results outside its installation folder. Use the installer from [distribution](../distribution/README.md).

**Windows x64:** Execute CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe, complete installation, and reopen CourseGrid Studio from Start.

**Linux (Ubuntu or Debian):** From the folder containing the installer:

```bash
sudo apt install --reinstall ./coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

From the project root, use `sudo apt install --reinstall ./distribution/coursegrid-studio_2.1.0_amd64.deb`. For development environment setup and source installation, see [source/README.md](../source/README.md#development-environment-link-2).

Press F1 for Quick Start or use About → View MIT License. On Linux, validate the installed sample with:

```bash
coursegrid-studio validate --input /usr/share/coursegrid-studio/examples/01-start.xlsx
```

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
3. Click **Solve**, then **Open result**. The status line should show `OPTIMAL | Objective: 0 | Audit: passed`. The log also shows the best bound, subject/time costs and their weights, idle periods and gap cost, placement-variable counts, model-build time, time to the first solution, search time, and the results folder.

Click **Help** or press **F1** for an offline guide to the example workflow and loading your own input. The **About** button shows the version and design credit; **View MIT License** opens the full license in a read-only window.

## Main functionalities: Validate, Diagnose, and Solve

The desktop and command line use the same validation and scheduling workflow.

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
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start --seconds 120 \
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
| **Seconds** | Positive, finite solver search limit in seconds; model building, auditing and export take additional time. Applies to Solve (default=`60`). |
| **Workers** | Integer from `1` to `128`; controls parallel CP-SAT search workers. More workers can change search results and increase resource use. Applies to Solve (default=`1`). |
| **Seed** | Integer from `0` to `2147483647`; controls solver randomization. A fixed seed and one worker help reproduce searches, although time limits and runtime differences can affect results. Applies to Solve (default=`42`). |
| **First feasible timetable** | Unchecked. When checked, stops search after the first feasible solution. Applies to Solve. |
| **Help** (question-mark icon) | Opens the offline Quick Start guide; also available with F1. |
| **About** (information icon) | Shows the application version, design credit, copyright and View MIT License action. |
| **Clear** | Empties the displayed log. Inputs, status, saved results, and active operations are preserved; subsequent progress messages continue to appear. |
| **Cancel** | Requests cancellation of an active Solve operation. |
| **Open result** | Opens `timetable.html` when available, otherwise `diagnostic.txt`. |

### Understanding Seconds, Workers, and Seed

**Seconds** sets the maximum solver search time. With `60`, the solver can search for up to 60 seconds; it can finish sooner if it proves optimality or infeasibility, or if **First feasible timetable** is enabled and a solution is found. Loading the input, building the model, auditing and writing files add time outside this limit. Increase it, for example to `300`, when a run returns `UNKNOWN` or when you want to give a `FEASIBLE` result more time to improve or prove optimality. More time does not guarantee a solution or a better objective.

**Workers** sets how many CP-SAT search workers can run in parallel. The default `1` is useful for repeatable comparisons and modest resource use. On a machine with enough CPU capacity and memory, try `4` or `8` to explore the search in parallel. More workers can use more CPU and memory and do not guarantee a faster or better result. Parallel runs may produce different timetables even with the same seed.

**Seed** selects the solver's randomization sequence. Keep the default `42` when comparing input changes; try another value, such as `7`, to explore a different search path. A larger seed is not better and does not increase the search time or solution quality by itself. For more repeatable experiments, keep the input, seed, worker count, encoding and software versions fixed, and use one worker. Time limits and machine performance can still affect the outcome, so a fixed seed does not guarantee an identical timetable.

For example, this run allows five minutes of search with four workers and seed 7:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start-300s \
--seconds 300 --workers 4 --seed 7
```

These settings affect Solve only. Validate and Diagnose do not perform a solver search.

### First feasible timetable

Select **First feasible timetable** in the desktop, or add `--first` on the command line, to stop searching as soon as the solver finds a timetable satisfying all hard constraints. The timetable still passes the same audit before export. This option is off by default.

Use it when you need an initial workable schedule quickly. The first timetable may have higher preference or gap penalties than one found by a longer optimization search. A feasible result does not establish that the objective is optimal; check the reported status. The solver may still report `OPTIMAL` if it can establish optimality immediately.

Leave this option unchecked to let the solver continue seeking a better objective and a proof of optimality within the Seconds limit. With either setting, the solver can finish sooner when it proves optimality or infeasibility. If no timetable is found before the search limit, the result can be `UNKNOWN`; enabling this option does not guarantee a timetable.

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/start-first \
--seconds 300 --first
```

This example allows up to five minutes of search but stops earlier when the first feasible timetable is found. The setting applies only to Solve.

### Model encoding

`--encoding` controls how the solver represents course sessions internally. It applies only to Solve (`solve`) and accepts `grouped` or `labelled`. **The default is `grouped` in both the desktop and command line**, so you can omit the flag for normal use. The desktop always uses `grouped` and has no encoding selector.

With **`grouped`**, interchangeable sessions of the same course share placement choices. For example, if two sessions have identical requirements, swapping their session numbers produces an equivalent timetable. Grouping avoids representing those equivalent choices separately and can reduce the number of model variables. Sessions with different fixed requirements remain in separate classes; grouping preserves their restrictions. Exported timetables still include individual session numbers.

With **`labelled`**, each session has its own placement variables, including sessions with identical requirements. This representation is useful for comparing model size and solver performance with the grouped encoding. It can produce a larger model when many sessions are interchangeable.

Both encodings enforce the same scheduling rules and objective. They can take different amounts of time and return different feasible timetables or objective values within a time limit. Grouping does not guarantee a faster search on every input. For routine scheduling, keep the default; use `labelled` for model comparison experiments.

These commands show the default and the explicit alternative. Each uses a separate results directory:

```bash
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/grouped
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/labelled \
--encoding labelled
```

The first command is equivalent to adding `--encoding grouped`. For a controlled comparison, keep the input, Seconds, Workers, Seed and First feasible timetable setting the same for both runs.

### Command-line interface (CLI)

CLI commands and options are English-only; supported input workbooks and questionnaires may use English or Spanish. Run the examples from the repository root with the installed command on your PATH. For a source installation, activate its virtual environment first. Linux packages also provide examples under `/usr/share/coursegrid-studio/examples/`. Quote paths containing spaces.

#### Commands

```text
coursegrid-studio COMMAND [OPTIONS]
coursegrid-studio examples DIRECTORY
```

| Command | Description |
| --- | --- |
| `solve` | Optimize a timetable and export any audited solution. |
| `validate` | Check input structure, references, and review decisions without optimization; successful validation does not prove feasibility. |
| `diagnose` | Check necessary scheduling and capacity conditions without optimization; no findings does not prove feasibility. |
| `examples DIRECTORY` | Generate synthetic workbooks, CSV tables, and the shared template in a new directory. |

The `examples` destination is positional: it does not accept `--input` or `--output`. Compact Solve syntax is described below. Running `coursegrid-studio` without any arguments is a usage error, not a solve operation.

#### Command-line options

| Option | Applies to | Default / explanation |
| --- | --- | --- |
| `--input PATH` | `validate`, `diagnose`, `solve` | Required. An `.xlsx` workbook or a directory containing CSV tables. |
| `--output PATH` | `diagnose`, `solve` | Default: `output`. Must be a new directory; existing results are not overwritten. |
| `--seconds N` | `solve` | Default: `60`. Positive, finite search limit in seconds; excludes model building, auditing, and export. |
| `--workers N` | `solve` | Default: `1`. Integer number of parallel search workers, from `1` to `128`. |
| `--seed N` | `solve` | Default: `42`. Integer random seed, from `0` to `2147483647`. |
| `--first` | `solve` | Default: disabled. Stop after finding the first feasible solution. |
| `--encoding grouped` | `solve` | Default encoding. Groups interchangeable sessions to reduce equivalent placement choices. |
| `--encoding labelled` | `solve` | Models sessions separately with the same rules and objective; useful for computational comparison. |
| `-h`, `--help` | Main command and all subcommands | Display usage and options. |
| `--version` | Main command | Display the installed application version. |

#### Usage examples

Display help or the installed version:

```bash
coursegrid-studio --help
coursegrid-studio solve --help
coursegrid-studio examples --help
coursegrid-studio --version
```

Generate examples without supplying an input workbook:

```bash
coursegrid-studio examples generated-examples
```

The destination must not already exist. It contains examples 01–05, the first example as CSV tables, and template.xlsx and template_spanish.xlsx populated with a minimal synthetic case. The template validates and solves without edits; Forms setup adds its review sheets automatically. The supplied paired workbook 06 is not generated. See the [example and template catalog](#complete-example-and-template-catalog-link-2) for contents and expected outcomes.

Validate, diagnose, optimize, or stop at the first feasible timetable:

```bash
coursegrid-studio validate --input user-guide/examples/01-start.xlsx
coursegrid-studio diagnose --input user-guide/examples/01-start.xlsx --output runs/diagnosis
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/optimized --seconds 60
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output runs/first --first
```

Use a fresh output path when repeating a command. Validate does not create a results directory.

#### Compact Solve syntax

When an invocation starts with input/search options, `solve` may be omitted:

```bash
coursegrid-studio --input user-guide/examples/01-start.xlsx --output runs/compact-first --first
```

This has the same behavior as explicitly placing `solve` before `--input`. All Solve options remain available; Validate and Diagnose require their explicit subcommands. Search options apply only to Solve. Help and version requests do not perform a solve.


### Results and input rules

Every Diagnose or Solve operation needs a new output directory on the command line; the desktop creates one automatically. Both operations write `summary.json` and `manifest.json`, which records the input hash, environment and run options.

| File | Contents / when written |
| --- | --- |
| `summary.json` | Status, review exceptions, and diagnostic or solver results. Solve reports include objective and bound information. |
| `manifest.json` | Input SHA-256, software environment, operation, options and status. |
| `diagnostic.txt` | Capacity-check explanations for Diagnose or a Solve with no timetable. |
| `timetable.xlsx`, `timetable.csv`, `timetable.html` | Audited timetable in spreadsheet, tabular and printable formats, when a solution exists. |
| `assignments.csv` | Selected instructor for each course, when a solution exists. |

Choose a starting workbook in [Choose a template](#choose-a-template-link-2) to prepare a new offer. See the [input reference](#input-reference) for the columns and scheduling rules. The [Google Forms guide](#create-a-google-form-for-instructor-intake-link-2) explains how to create an English or Spanish questionnaire and export a reviewed workbook. The scheduler accepts reviewed workbooks with English or Spanish table headers.



<a name="input-reference"></a>
<a name="input-reference-link-2"></a>
<a name="input-reference-link-3"></a>
<a name="input-reference-link-4"></a>

## Input reference

Start with a copy of either [template](#choose-a-template-link-3) or the [first example](examples/01-start.xlsx). CourseGrid Studio accepts two input formats:

- **Excel workbook.** Use one worksheet per table and give each worksheet the corresponding table name, such as `courses`.
- **CSV folder.** Save each table as a comma-separated UTF-8 file named after the table, such as `courses.csv`. Keep all files in the same folder.

Use the same ID for an item wherever it appears. In Excel, format cells containing IDs or period ranges as **Text** before entering values. This preserves leading zeros in IDs such as `001` and prevents Excel from converting ranges such as `2-4` into dates.

Columns can appear in any order. Display names are optional. If a name is blank, CourseGrid Studio displays the ID.

For supported Spanish worksheet names, column headers, and values, see [Appendix: Spanish input equivalents](#appendix-spanish-input-equivalents).


### How the tables describe a teaching offer

Prepare the data in this order:

1. Define the calendar in days and periods; period numbers are positions within each day, while start/end values are clock times.
2. Register instructors, student groups, and rooms. IDs connect rows across tables; names only label exported results.
3. Describe each course's group, weekly sessions, duration, room requirements, and daily rules.
4. Either assign an instructor explicitly or leave staffing open and supply approved instructor–subject pairs.
5. Add mandatory restrictions in blocks/fixed and optional avoidance costs in preferences. If using reviewed questionnaires, include reception/availability and finish review before solving.
6. Choose objective weights and instructor gap penalties. These change which feasible timetable is preferred; they do not relax a mandatory rule.

A subject identifies teaching content, a course is an offering of that subject to one group, a session is one weekly meeting, and a period is the indivisible calendar unit occupied by a meeting. One duration-two session uses two consecutive periods. Two separate duration-one sessions remain distinct meetings, even when arranged consecutively.



<a name="core-tables"></a>

### Core tables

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

Instructor and group loads count occupied periods. Thus two duration-two sessions contribute four weekly periods. Instructor min_weekly/max_weekly bound the weekly total; max_daily bounds a single day's occupied periods. A group may attend at most one meeting at a time, as may an instructor or a room. Room capacity must be at least the group's size.

A duration-two meeting needs adjacent clock times: a period ending at 10:00 cannot continue into a period starting at 11:00. The consecutive/min_block rules likewise require an unbroken, same-room daily block. Distinct_days restricts the number of sessions per day, whereas max_daily limits their combined duration. An inactive instructor is excluded, and a course cannot be fixed to an inactive instructor.

### Staffing, hard blocks and preferences

| Table | Columns and interpretation |
| --- | --- |
| `subjects` | Optional catalog with `id`, `name` and `semester`. If supplied, it must contain the subjects used by courses and eligibility rows. Without it, course subject IDs form the catalog. |
| `eligibility` | `instructor`, `subject`, `rank`, `status`, `experience`, `response_id`. The subject preference rank determines the staffing cost, as explained below. In direct mode, a blank status defaults to `APPROVED`. `REJECTED` excludes a pair from open staffing. `experience` may be `YES`, `NO` or `UNDECLARED` and is metadata. |
| `blocks` | `entity`, `id`, `day`, `period`. Any blocked occupied period rules out the placement. Day and period selectors can be individual values, `*` or inclusive ranges such as `Mon-Wed` and `2-4`. Overlapping ranges combine. |
| `fixed` | `course`, `session`, `day`, `period`, `room`. `period` is a required start. Use a session number (1 through the number of sessions) or `*` to address every session. Blank day or `*` allows any day. Blank room allows any eligible room. A wildcard rule and a numbered rule both apply to that session. |
| `preferences` | `entity`, `id`, `day`, `period`, `penalty`. Day and period may be individual or `*`. Each matching occupied period adds the integer penalty. Distinct matching rules and reviewed avoidance charges add. |
| `settings` | `key`, `value`. Set `subject_weight` (default 1), `time_weight` (1) or `avoidance_penalty` (3). Each takes an integer from 0 to 1000. |

Scope a block or preference to `global` with ID `*`, or to a specific `instructor`, `group`, `course` or `room`. Blank day or period means all for these two tables. A period-3 block rules out both a one-period session starting in period 3 and a two-period session starting in period 2 that occupies period 3. A room fixed explicitly must still fit the group, match the requested type and be available for the whole session.

#### Subject preference rank

`rank` records how strongly an instructor prefers to teach a particular **subject**. It belongs to an instructor–subject pair in `eligibility`: **1 is the highest preference**, and larger numbers indicate lower preferences. It is not an instructor's seniority, teaching experience, qualification score, or position in the timetable.

The input schema accepts integer ranks from **1 through 6**. Each selected course assignment contributes `rank - 1` to `subject_cost`:

| Rank | Meaning | Staffing cost per assigned course |
| --- | --- | ---: |
| `1` | First preference | 0 |
| `2` | Second preference | 1 |
| `3` | Third preference | 2 |
| `4` | Fourth preference | 3 |
| `5` | Fifth preference | 4 |
| `6` | Sixth preference | 5 |

The objective multiplies this cost by `subject_weight` (default `1`). For example, if I1 has rank 1 for S1 and I2 has rank 3, assigning an S1 course to I1 adds zero staffing cost; assigning it to I2 adds 2. With `subject_weight=2`, those objective contributions become 0 and 4. The charge applies **once per course assignment**, not once per weekly session. Several courses of the same subject each contribute their own assignment cost.

Rank is a preference penalty, not a mandatory assignment rule. The optimizer considers it together with time preferences, idle-period penalties, availability, teaching loads, and all other constraints. A lower-ranked instructor can therefore be selected when this is necessary for feasibility or improves the total objective. A rank-1 pair still needs approval for open staffing; a `REJECTED` pair is excluded regardless of its rank.

A blank rank is treated as `1`. For explicitly fixed staffing, the course assignment authorizes the pairing: its recorded rank is used even if its eligibility status is rejected; if no instructor–subject row exists, the assignment has staffing cost 5. Other scheduling constraints and review requirements still apply.

The English and Spanish questionnaires both offer **up to five subject choices**, producing ranks 1–5 in choice order. Rank 6 is supported by the input schema but is not an additional questionnaire choice. The `experience` response is separate metadata and does not change the rank cost. Review the captured ranks and approval decisions before solving.

#### Time avoidance, gaps, and the total objective

- **Time preference means avoidance:** each preferences row assigns an integer penalty from 0 to 1000 to matching occupied periods. A larger penalty makes a placement less desirable but still allowed; use blocks to forbid it.
- **Duration matters:** a penalty of 2 on every Wednesday period costs 4 for a duration-two Wednesday meeting. The cost is charged per occupied period, unlike the rank cost charged per course assignment.
- **Reviewed avoidance:** a PREFERENCE decision in availability adds avoidance_penalty (default 3) for that instructor/day/period. AVAILABLE adds no charge, and BLOCK prohibits teaching there.
- **Gap:** an instructor's unoccupied numbered period between their first and last meetings on the same day. Empty periods before the first or after the last meeting do not count. A blocked period still counts if it lies between meetings; an unnumbered clock break is not an extra period.
- **Gap penalty:** instructors.gap_penalty is the cost per such idle period, default 0. Zero permits cost-free gaps without hiding their count.
- **Gap tradeoff:** moving a meeting to a less-preferred time can remove gaps. The solver compares the resulting avoidance cost with the saved gap charge, subject to every hard rule.

The minimization objective is:

```text
subject_weight × subject_cost + time_weight × time_cost + gap_cost
```

Here subject_cost sums rank penalties once per assigned course, time_cost sums explicit and reviewed avoidance penalties over occupied periods, and gap_cost sums each instructor's gap count multiplied by their gap_penalty. Subject/time weights default to 1; setting either weight to 0 removes that component's influence, not its associated eligibility or availability constraints. All three settings keys and instructor gap penalties accept integers from 0 to 1000. summary.json reports raw costs, weights, the idle-period count, and the final objective; the audit recomputes them from the timetable.

#### Empty sheets and combined rules

- A header-only blocks or preferences sheet adds no explicit rules. It does not erase reviewed availability decisions.
- A header-only settings sheet uses the defaults documented above. A filled settings row sets its named value; omitted keys keep their defaults.
- Explicit blocks and reviewed BLOCK decisions combine. Matching explicit preference rows and reviewed avoidance charges add, rather than replace each other.
- Fixed placement/staffing rules remain subject to availability, eligibility exceptions, loads, room requirements, and clock continuity. A preference never authorizes a blocked placement.
- Keep headers on optional empty sheets. Do not add an empty subjects catalog unless you will populate it: once supplied, it must contain the subjects used in courses and eligibility.
- Empty reception/availability sheets are different: their presence enables reviewed intake, so missing responses and unresolved decisions can prevent validation. Use the shared template without adding review sheets when questionnaire review is not intended.



<a name="create-a-google-form-for-instructor-intake"></a>
<a name="create-a-google-form-for-instructor-intake-link-2"></a>
<a name="create-a-google-form-for-instructor-intake-link-3"></a>

## Create a Google Form for instructor intake

The intake scripts create a linked Google Form in English or Spanish. The administrative menu uses English. Either template’s worksheet names and headers are supported; review dropdown labels follow the setup language. Download the reviewed workbook as an Excel file for CourseGrid Studio. The [input reference](#input-reference-link-2) defines the scheduler fields and status codes.

### Administrative workbook and worksheet requirements

The administrative spreadsheet is the **native Google Sheets document containing the teaching-offer tables**, with Apps Script opened from that same document. It is not the Google Form, a standalone script project, or only the raw form-response tab.



<a name="choose-a-template"></a>
<a name="choose-a-template-link-2"></a>
<a name="choose-a-template-link-3"></a>
<a name="choose-a-template-link-4"></a>
<a name="choose-a-template-link-5"></a>

### Choose a template

| Template | Starting workbook |
| --- | --- |
| [template.xlsx](examples/template.xlsx) | English worksheet names and column headers, with a runnable sample offer for direct scheduling or questionnaire intake. |
| [template_spanish.xlsx](examples/template_spanish.xlsx) | Spanish worksheet names and column headers for the same scheduling workflow. Sample IDs, day and room-type labels, numeric defaults, and wildcards remain unchanged. |

Both generated workbooks contain the same runnable minimal offer and validate without edits. Copy one, then replace its synthetic data with your own before setting up a real offer; the [questionnaire trial](#questionnaire-trial-with-the-shared-template) describes the included sample. Either template works with either questionnaire setup function. The setup function selects the questionnaire and review dropdown language independently of browser or Google Account language.

For the complete capture-to-scheduling workflow, retain these worksheet groups:

| Worksheets | Requirement |
| --- | --- |
| days, periods, instructors, groups, rooms, courses | Six core scheduling sheets; populate before using the full workflow. See [Core tables](#core-tables) for required and optional columns. |
| reception, availability, eligibility | Managed review sheets; setup creates missing sheets or initializes entirely empty ones. Existing populated sheets must have exactly the headers below in any order, without extra columns. Existing Spanish headers are also accepted; use the canonical header sets below when creating sheets manually. |
| subjects | Optional subject catalog. If present, it needs nonempty, distinct id values; name/semester are optional. Otherwise subjects come from courses.subject, falling back to the course id. |
| blocks, fixed, preferences, settings | Optional scheduling rules/weights. Their column definitions are in Staffing, hard blocks and preferences above. These sheets are not created by form setup. Retain them when importing/exporting an offer that uses them. |
| Linked raw form-response tab | Created by Google Forms when linked. Do not create or rename this tab as reception; synchronization derives reviewed tables from the linked form's responses. |

Questionnaire setup itself reads instructors (id; optional name/active), days (day; optional order), periods (period/start/end), and either subjects (id; optional name) or courses (id; optional subject). It does not validate the full groups/rooms/course scheduling schema, so a successful form setup is not proof that the offer is ready to solve. The six-core-sheet requirement above applies to the final CourseGrid input.

The review sheets require these complete header sets for Apps Script, even though some columns are optional for a direct optimizer import:

| Worksheet | Exact header set |
| --- | --- |
| reception | instructor, status, response_id, date, detail, allow_duplicate_subjects, errors |
| availability | instructor, day, period, decision, response_id, answer |
| eligibility | instructor, subject, rank, status, experience, response_id |



<a name="set-up-the-questionnaire"></a>

### Set up the questionnaire

| Step | Where | Action |
| --- | --- | --- |
| 1. Import | New blank Google Sheets document → File → Import → Upload | Select the workbook from [Choose a template](#choose-a-template-link-4). Choose Replace spreadsheet **only in this blank document** and import all tabs. If opening an Excel file directly from Drive, use File → Save as Google Sheets instead. |
| 2. Check data | Administrative spreadsheet | Check the sheet names and headers above. For a new offer, replace the synthetic rows in the six core tables with your data. Keep IDs consistent and period times in HH:MM format. |
| 3. Add scripts | Same spreadsheet → Extensions → Apps Script → Editor  | Name the project: CourseGrid Studio. Create two script files named Intake and Review, then paste the contents of [Intake.gs](forms/Intake.gs) and [Review.gs](forms/Review.gs). The editor supplies the .gs extension. Replace existing contents rather than creating duplicate functions. |
| 4. Enable Sheets service | Apps Script editor → Editor → Services → + (Add a service) | Select Google Sheets API / Sheets API, version v4, identifier Sheets, and click Add. Skip if already listed. Setup and synchronization need this service to apply review dropdowns; synchronization also writes the review sheets together. The scripts do not enable it automatically. |
| 5. Create form | Apps Script function selector | Return to Intake and select `setupIntake`. For Spanish, select `setupIntakeSpanish`. Click **Run** and authorize the requested access to Google Forms and Google Sheets. Do not use `onOpen` as the setup function. |
| 6. Publish | Form edit link in the execution log | Check respondent access, publish the form, and open its respondent link. Reopen the administrative spreadsheet to see CourseGrid Studio → Show form links. |
| 7. Test and review | Respondent form, then administrative spreadsheet | Submit a trial response, then choose **CourseGrid Studio → Sync responses**. Follow [Review the responses](#review-the-responses); the [questionnaire trial](#questionnaire-trial-with-the-shared-template-link-2) supplies sample data. |
| 8. Export and validate | Google Sheets, then CourseGrid Studio | Follow [Export the reviewed input](#export-the-reviewed-input) to download, validate, and solve the completed workbook. |

References: [Excel import/conversion](https://support.google.com/docs/answer/9331167?hl=en), [Sheets service setup](https://developers.google.com/apps-script/guides/services/advanced), [authorization](https://developers.google.com/apps-script/guides/services/authorization), and [automatic onOpen menu](https://developers.google.com/apps-script/guides/triggers#onopene).


### Questions generated by the script

| Form element | Values and purpose |
| --- | --- |
| Instructor | Required dropdown drawn from active rows of `instructors`. Each option shows the ID and the name when present. |
| Availability grid | One required multiple-choice grid per day in `days`. Each row shows a period and its time interval. |
| Subject request | Up to five optional subject choices. The first choice has rank 1 and the fifth has rank 5. Each subject appears at most once in a valid response. |
| Teaching experience | Optional for each requested subject: English choices are `YES`, `NO`, `UNDECLARED`; Spanish choices are `Sí, la he impartido`, `No la he impartido`, `Sin declarar`. Synchronization records `YES`, `NO` or `UNDECLARED` for the coordinator in either language. |
| Notes | Optional comments for the coordinator. Read them in the linked responses tab. |

| English form | Spanish form | Value in `availability.answer` |
| --- | --- | --- |
| Available | Disponible | `Available` |
| Prefer to avoid | Prefiero evitarlo | `Prefer to avoid` |
| Unavailable | No disponible | `Unavailable` |

Run the setup function for the linked form's language again to refresh instructor and subject choices and reapply dropdowns to existing and future review rows. To update an existing script project, replace both script files in step 3 and rerun its setup function, then **Sync responses**. Preserve the document properties, linked form, raw responses, and review sheets. The workbook stores its form language, question IDs and period grid; start with a new intake workbook for a different calendar or questionnaire language.



<a name="review-the-responses"></a>
<a name="review-the-responses-link-2"></a>
<a name="review-the-responses-link-3"></a>
<a name="review-the-responses-link-4"></a>

### Review the responses

After **CourseGrid Studio → Sync responses**, review the administrative spreadsheet in this order. Use the dropdowns between synchronization runs; setup and synchronization apply them to existing and future review rows.

| Editable field | English dropdown | Spanish dropdown | Coordinator decision |
| --- | --- | --- | --- |
| availability.decision | PENDING, AVAILABLE, PREFERENCE, BLOCK | PENDIENTE, DISPONIBLE, PREFERENCIA, BLOQUEO | Compare the respondent's answer with the scheduling needs: AVAILABLE adds no restriction or charge, PREFERENCE adds the configured avoidance charge, and BLOCK prohibits teaching. |
| eligibility.status | PENDING, APPROVED, REJECTED | PENDIENTE, APROBADO, RECHAZADO | Approve or reject each requested instructor–subject pair; open staffing can select only approved pairs. |
| reception.allow_duplicate_subjects | 0, 1 | 0, 1 | Leave blank or choose 0 normally; choose 1 only for a reviewed [duplicate-subject exception](#where-to-set-allow_duplicate_subjects). |

1. **Check reception.** Each active instructor has a row. Generated status OK means capture checks passed, NO_RESPONSE means no current submission, and ERROR identifies problems in errors. Request a submission or correction as needed. Record coordinator notes in detail (free text).
2. **Review availability.** Choose a final decision for every instructor, day, and period. PENDING / PENDIENTE is an introductory state, not a final availability decision.
3. **Review eligibility.** Check the requested subject and rank, then approve or reject it. Preserve administrative rows whose response_id is MANUAL. The fixed-staffing exception for pending eligibility is described in [Reviewed intake](#reviewed-intake).

Keep generated response IDs, dates, reception status/errors, answers, ranks, and experience under script control. Reception OK is a capture result, not approval of a subject or availability slot. Synchronization retains decisions for an unchanged response revision and preserves manual eligibility pairs. New or edited submissions reset their response-based decisions to PENDING / PENDIENTE; deleted or superseded responses are removed from the current review tables. Repeating setup or synchronization does not duplicate current records. Existing canonical English decisions remain readable in Spanish workflows.

The displayed Spanish choices normalize to the same scheduling inputs as English, including when setupIntakeSpanish is used with template.xlsx. CSV and manual workbook input can still use the codes in the [input reference](#input-reference-link-3) and [Spanish equivalents](#appendix-spanish-input-equivalents-link-2).



<a name="reviewed-intake"></a>
<a name="reviewed-intake-link-2"></a>

#### Reviewed intake

The presence of `reception` or `availability` enables reviewed intake. It is ready for scheduling when:

- Every active instructor has a current `OK` response, an authorized [duplicate-subject exception](#where-to-set-allow_duplicate_subjects-link-2), or the no-response exception below.
- For each instructor with a current response, `availability` covers every day and period with a final decision and the matching `response_id`.
- Each `eligibility` row uses the current `response_id` or `MANUAL`. Courses with open staffing have at least one approved active instructor with a current response. A `PENDING` eligibility status is allowed only for a pair explicitly fixed in `courses`; fixed staffing remains subject to availability, load, and placement rules.

An instructor who has not submitted a response may teach **only courses explicitly assigned to them**. To use this exception, all four conditions must hold:

- Set `allow_no_response` to `1` on the instructor’s row in `instructors`.
- Explicitly assign at least one course to the instructor.
- Leave `availability` free of rows for that instructor.
- In `reception`, either omit the instructor’s row or set its status to `NO_RESPONSE` and leave `response_id` blank.



<a name="where-to-set-allow_duplicate_subjects"></a>
<a name="where-to-set-allow_duplicate_subjects-link-2"></a>

#### Where to set `allow_duplicate_subjects`

In `reception`, find the row for the instructor’s current response and use the `allow_duplicate_subjects` dropdown. Forms setup places this field in column F. If the columns have been reordered, locate it by its header. For CSV or manual input, enter the value in the same column in `reception.csv` or the workbook.

| Value | Effect |
| --- | --- |
| Blank or `0` | Duplicate subject requests remain capture errors. |
| `1` | Accept the response if duplicate subject requests are its only capture errors. For each repeated subject, keep the first occurrence, which has the highest priority. |



<a name="export-the-reviewed-input"></a>

### Export the reviewed input

1. **Check readiness.** Complete [Review the responses](#review-the-responses-link-2) and the [reviewed-intake requirements](#reviewed-intake-link-2).
2. **Download the workbook.** In Google Sheets, choose **File → Download → Microsoft Excel (.xlsx)**. Keep the reviewed sheets and their current response IDs together in the same workbook.
3. **Validate and solve.** Launch CourseGrid Studio, click **Excel**, select the downloaded workbook, and click **Validate**. Resolve reported input errors in the administrative spreadsheet, download again, and repeat validation. Once the status is VALIDATED, choose a **Results folder** and click **Solve**. Check the solver status, objective value, and audit results.

The catalog below describes each synthetic example and its expected results.



<a name="complete-example-and-template-catalog"></a>
<a name="complete-example-and-template-catalog-link-2"></a>
<a name="complete-example-and-template-catalog-link-3"></a>

## Complete example and template catalog

The preceding sections define the input fields, objective, and questionnaire review process. This catalog applies them progressively: staffing, resources, the gap tradeoff, infeasibility, encoding comparison, and a questionnaire trial using the shared template. All distributed data is synthetic.

- Workbooks and the shared template are in [examples/](examples/).
- Commands assume the repository root and an available `coursegrid-studio` command; choose a fresh output directory each time.
- Desktop users open the same input with **Excel** or **CSV folder**, then use **Validate** and **Solve**.
- Inspect `summary.json` for costs and audit, and timetable.xlsx or timetable.html for the actual placement. A missing timetable is expected for an infeasible input.

| Input | Learning objective | Included in experiment runner? |
| --- | --- | --- |
| [01-start.xlsx](examples/01-start.xlsx) | Joint instructor and time selection | Yes |
| [01-start-csv/](examples/01-start-csv/) | Equivalent CSV representation of 01 | No |
| [02-resources.xlsx](examples/02-resources.xlsx) | Resource, load, fixed-start, and contiguous-block rules | Yes |
| [03-gap-off.xlsx](examples/03-gap-off.xlsx) | Reviewed availability without gap charges | Yes |
| [04-gap-on.xlsx](examples/04-gap-on.xlsx) | Trade time avoidance against gap charges | Yes |
| [05-infeasible.xlsx](examples/05-infeasible.xlsx) | Diagnose a deliberately contradictory fixed rule | Yes |
| [06-paired-offer.xlsx](examples/06-paired-offer.xlsx) | Compare grouped and labelled encodings | No |
| [template.xlsx](examples/template.xlsx) | English starting workbook for direct scheduling or either questionnaire language | No |
| [template_spanish.xlsx](examples/template_spanish.xlsx) | Spanish core worksheet names and headers with the same runnable sample offer | No |

### 01: staffing and time preferences, Excel and CSV

- **Calendar:** Monday, with periods 08:00–09:00 and 09:00–10:00.
- **Resources:** group G1 has 16 students; classroom R1 has capacity 24.
- **Course:** INTRO needs one duration-one session and has open staffing for subject S1.
- **Ranks:** I1 has rank 1 and I2 rank 2 for S1; `subject_weight=2` makes their staffing contributions 0 and 2.
- **Time avoidance:** I1 incurs penalty 3 in period 1. Choosing I1 in period 2 avoids both staffing and time penalties.
- **Expected result:** OPTIMAL, objective 0, INTRO assigned to I1 in Monday period 2, audit passed.
- **CSV counterpart:** courses.csv, days.csv, eligibility.csv, groups.csv, instructors.csv, periods.csv, preferences.csv, rooms.csv, and settings.csv represent the corresponding workbook sheets. This tests another import format, not a separate mathematical instance.

```bash
coursegrid-studio validate --input user-guide/examples/01-start.xlsx
coursegrid-studio solve --input user-guide/examples/01-start.xlsx --output experiments/output/start-excel
coursegrid-studio validate --input user-guide/examples/01-start-csv
coursegrid-studio solve --input user-guide/examples/01-start-csv --output experiments/output/start-csv
```

### 02: resources, fixed rules, and clock breaks

- **Calendar:** Monday–Wednesday; periods 08:00–09:00, 09:00–10:00, 11:00–12:00, and 12:00–13:00. A duration-two meeting cannot cross the 10:00–11:00 clock break.
- **Group:** G1 has 18 students and `max_daily=2`, measured in occupied periods.
- **Rooms:** labs L1 and L2 have capacities 24 and 12; R1 and R2 are classrooms. L2 is too small and is blocked throughout the calendar.
- **LAB course:** two duration-two sessions, `room_type=lab`, and `distinct_days=1`. Both start in period 1; session 2 is fixed to Wednesday in L1.
- **Global block:** Tuesday periods 1–2 are unavailable, so LAB's other session falls on Monday.
- **Instructor loads:** I2 has `min_weekly=max_weekly=4`, forcing the four LAB periods onto I2. I1 teaches the fixed-staffing WORK course.
- **WORK course:** two duration-one sessions, `max_daily=2`, `consecutive=1`, and `min_block=2`. Its first session is fixed to Tuesday period 3 in R1, so the other follows in period 4 in the same room.
- **Time avoidance:** LAB has penalty 2 for every occupied Wednesday period. Its two-period Wednesday meeting contributes 4, even though that meeting is compulsory.
- **Expected result:** OPTIMAL, subject_cost 1, time_cost 4, objective 5, no idle periods, audit passed. Inspect the Monday/Wednesday labs and Tuesday workshop block.

```bash
coursegrid-studio solve --input user-guide/examples/02-resources.xlsx --output experiments/output/resources
```

### 03 and 04: reviewed intake and the gap tradeoff

- **Calendar/resources:** Monday periods 1–4 (08:00–12:00), two instructors, two groups, and two classrooms.
- **Fixed staffing:** START is assigned to I1 in period 1; OTHER is assigned to I2 in period 4. END has open staffing but is approved only for I1.
- **Reviewed response:** I1 has revision REV1 and decisions AVAILABLE, PREFERENCE, BLOCK, AVAILABLE. Period 2 carries the default avoidance charge 3; period 3 cannot be taught.
- **No-response exception:** I2 has `allow_no_response=1` for fixed staffing. OTHER remains authorized by its course assignment despite a rejected eligibility row. This does not authorize I2 for END.
- **Optional sheets:** `blocks`, `preferences`, and `settings` contain headers only; all other sheets used by 01 and 02 are also present. The empty-sheet rules described in the input reference apply: availability decisions remain active and default weights are used.
- **Single controlled difference:** `instructors!H2`, I1's `gap_penalty`, is 0 in 03 and 5 in 04. All other cell values agree.
- **Tradeoff:** END in period 2 costs 3 and leaves no gap. END in period 4 avoids that time charge but leaves periods 2 and 3 idle. The blocked period still counts as an internal idle period, as defined earlier.

| Example | Gap penalty per idle period | Cost with END in period 2 | Cost with END in period 4 | Expected optimum |
| --- | ---: | ---: | ---: | --- |
| 03: gap off | 0 | 3 | 2 × 0 = 0 | Period 4; objective 0, two idle periods. |
| 04: gap on | 5 | 3 | 2 × 5 = 10 | Period 2; objective 3, no idle periods. |

- **Interpretation of 04:** paying 3 for a less-preferred time is preferable to paying 10 for gaps. Staffing costs are zero in both cases.
- **Checks:** both results are OPTIMAL with audit passed. Compare time_cost, idle_periods, gap_cost, and the instructor timetable; an idle-period count is different from its charged cost.

```bash
coursegrid-studio solve --input user-guide/examples/03-gap-off.xlsx --output experiments/output/gap-off
coursegrid-studio solve --input user-guide/examples/04-gap-on.xlsx --output experiments/output/gap-on
```

### 05: intentional infeasibility and diagnosis

- **Starting point:** the reviewed gap-on input from 04.
- **Contradiction:** END is fixed to period 3, but its only eligible instructor, I1, has a BLOCK decision there.
- **Validate:** succeeds because the workbook is structurally valid.
- **Diagnose:** identifies the contradictory placement; inspect diagnostic.txt and summary.json.
- **Solve:** proves INFEASIBLE and produces reports without timetable exports. This is the intended outcome.

```bash
coursegrid-studio validate --input user-guide/examples/05-infeasible.xlsx
coursegrid-studio diagnose --input user-guide/examples/05-infeasible.xlsx --output experiments/output/infeasible-diagnosis
coursegrid-studio solve --input user-guide/examples/05-infeasible.xlsx --output experiments/output/infeasible-solve
```

### 06: paired grouped/labelled comparison

- **Calendar:** five days, eight periods per day, 07:00–15:00.
- **Scale:** eight courses, each with four duration-one sessions; 32 meetings in total.
- **Instructors:** four instructors, each with weekly load exactly 8 and daily maximum 4.
- **Groups/rooms:** four groups of 20 students with daily maximum 6, one classroom, and one laboratory.
- **Courses:** open staffing for S-LAB and S-LEC, daily maximum 2, and consecutive sessions on each occupied day.
- **Rules:** 16 instructor block rows, 40 preference rows, and two fixed sessions per course (16 fixed rows).
- **Comparison:** solve the same workbook with both encodings, retaining search limit 2 seconds, one worker, and solver seed 42.
- **Model-size reference:** 1,214 grouped placement variables versus 2,366 labelled placement variables.
- **Objective reference:** certified optimum 7, consisting of subject_cost 4 and time_cost 3, with gap_cost 0 and audit passed. A short execution may instead be FEASIBLE or UNKNOWN; inspect status and bound rather than expecting a proof within every two-second limit.
- **Interpretation:** equivalent encodings need not return identical timetables. The separate [experiment design](../experiments/README.md#experiment-c-the-distributed-paired-offer) explains how this workbook differs from the factorial benchmark.

```bash
coursegrid-studio validate --input user-guide/examples/06-paired-offer.xlsx
coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx --output experiments/output/paired-example-grouped --encoding grouped --seconds 2 --workers 1 --seed 42
coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx --output experiments/output/paired-example-labelled --encoding labelled --seconds 2 --workers 1 --seed 42
```



<a name="questionnaire-trial-with-the-shared-template"></a>
<a name="questionnaire-trial-with-the-shared-template-link-2"></a>

### Questionnaire trial with the shared template

Copy [template.xlsx](examples/template.xlsx). It already contains the following synthetic case; no data entry is needed for the trial. Unlisted optional cells are blank.

| Worksheet | Included trial data |
| --- | --- |
| days | One row: day=Mon, order=1. |
| periods | Two rows: period=1, start=08:00, end=09:00; period=2, start=09:00, end=10:00. |
| instructors | One row: id=I1. |
| groups | One row: id=G1, size=16. |
| rooms | One row: id=R1, capacity=24, type=classroom. |
| courses | One row: id=INTRO, group=G1, sessions=1, duration=1, subject=S1, instructor=I1. |

- **Without Forms:** this populated six-sheet workbook validates and solves directly. Fixed instructor I1 requires no eligibility sheet; without a recorded rank, its staffing cost and objective are 5, as defined in the rank reference. For open staffing, leave courses.instructor blank and add an eligibility sheet using the input-reference columns and eligible instructor–subject pairs.
- **With Forms:** follow the [shared setup, review, and export workflow](#set-up-the-questionnaire) using a fresh copy of either [template](#choose-a-template-link-5). For the trial, respond as I1, request S1 at rank 1, and choose Available for both periods (Disponible in Spanish). During review, choose AVAILABLE / DISPONIBLE for both slots and APPROVED / APROBADO for the I1/S1 pair.
- **Expected result after review:** OPTIMAL, objective 0, one INTRO meeting taught by I1 in R1, audit passed. The rank-1 response removes the direct-input fallback staffing cost of 5. Either period is optimal. Both questionnaire languages produce equivalent normalized scheduling inputs.
- **Live verification:** repeat the trial for English and Spanish, including Spanish setup on the English template. Synchronize twice and rerun setup: current records must not duplicate and completed decisions must remain. Use a text instructor ID such as 001 to check preservation through export. Edit a response to check that its review decisions reset, and delete it to check NO_RESPONSE. Export each equivalent reviewed offer and confirm the expected validation and scheduling result above.
- **Test scope:** local Node tests simulate Google services; live authorization, publishing, and response collection still require Google Sheets and Forms.

```bash
coursegrid-studio validate --input user-guide/examples/template.xlsx
coursegrid-studio solve --input user-guide/examples/template.xlsx --output experiments/output/template-direct
```

### Shared template and example regeneration

- **Generated set:** the CLI creates workbooks 01–05, 01-start-csv/, template.xlsx, and template_spanish.xlsx. **It does not generate 06-paired-offer.xlsx**; preserve that supplied workbook separately.
- **Packaging:** installers copy the whole user-guide/examples directory, including 06. Generated examples and bundled examples therefore have different coverage.
- **Scope:** only the listed synthetic inputs belong to this distribution; there is no public 08 example. See the [experiment README](../experiments/README.md) for benchmark commands and outputs.

```bash
coursegrid-studio examples experiments/output/regenerated-examples
```

## Troubleshooting

Use a writable, new results directory. Run Validate first and resolve missing columns, unknown IDs and pending review decisions. For INFEASIBLE results, run Diagnose and inspect diagnostic.txt. UNKNOWN means no solution was found within the search limit; increase Seconds. On Linux, launch from a terminal to inspect errors and install the package through APT so system dependencies are resolved.


### Desktop report details

Validate displays the validated course and instructor counts and any review exceptions. Diagnose displays the number of diagnostic findings and their messages. Solve displays the returned objective and best bound, audit outcome, costs, model size, and timings. Fields that are unavailable (for example an objective when no timetable was found) are omitted rather than displayed as zero. A cancellation request is reported separately from the solver status, since an audited incumbent may still be available. Subject and time costs are shown before weighting; the total objective is `subject_weight * subject_cost + time_weight * time_cost + gap_cost`. For the first example both raw costs and gap cost are zero, so objective 0 is expected. Timings vary across machines.

CourseGrid Studio 2.1.0 includes these report details and Clear on Linux and Windows. Use the supplied examples or generate them with the CLI `examples` command.



<a name="appendix-spanish-input-equivalents"></a>
<a name="appendix-spanish-input-equivalents-link-2"></a>

## Appendix: Spanish input equivalents

Use [template_spanish.xlsx](examples/template_spanish.xlsx) for the Spanish core worksheet names and column headers. It contains the same minimal offer as the English template; sample IDs, day and room-type labels, numeric defaults, and wildcards remain unchanged. The workbook has no Excel dropdowns. For questionnaire setup and the English/Spanish review dropdown values added in Google Sheets, see [Review the responses](#review-the-responses-link-3).

For optional tables, use the English names and headers in the [input reference](#input-reference-link-4). Spanish column aliases require a Spanish worksheet name (or CSV filename stem) on desktop import; controlled Spanish values work with either language's table names. Keep spelling and capitalization exact, and do not supply both language versions of a table or column.

These optional manual-input values are accepted but do not appear in the template:

| Field | Supported Spanish → English equivalents | Use |
| --- | --- | --- |
| entity | maestro → instructor; grupo → group; curso → course; salon → room | Select the target of a block or preference rule. |
| experience | SI → YES; NO_DECLARADA → UNDECLARED | Record experience in manual eligibility or CSV input; NO is unchanged. Use SI without an accent. |
| key | peso_materias → subject_weight; peso_horario → time_weight; penalizacion_evitar → avoidance_penalty | Set objective weights and avoidance cost in settings. |

IDs and matching day/room-type labels are preserved, not translated; keep references consistent. Generated review metadata stays under script control as described in [Review the responses](#review-the-responses-link-4).

---

Part of the [CourseGrid Studio](https://github.com/agarciam/coursegrid-studio) project.

Developed by Andrés García.

See the main repository for licensing and citation information.
