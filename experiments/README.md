# CourseGrid Studio experiments

[Project overview](../README.md)

This README documents every experiment implemented by [run.py](run.py) and [offers.py](offers.py), the separate paired workbook experiment, output interpretation, and the boundary between demonstrations, regression tests, and paper evidence. The [user guide example catalog](../user-guide/README.md#cg-complete-example-and-template-catalog) describes every distributed input and its expected behavior.

## Environment and version

Execute commands from the repository root after following [source/README.md](../source/README.md#cg-development-environment). Use CourseGrid Studio **2.1.0**, 64-bit Python **3.12**, OR-Tools **9.15.6755**, and openpyxl **3.1.5**. The runner rejects a different application version. Install the pinned runtime dependencies using:

```bash
.venv/bin/python -m pip install -c source/packaging/runtime-constraints.txt '.[test]'
```

The constraints also pin absl-py 2.5.1, et-xmlfile 2.0.0, immutabledict 4.3.1, numpy 2.5.5, pandas 3.1.1, protobuf 6.33.6, python-dateutil 4.0.0, typing-extensions 4.16.0, and tzdata 2026.6. On Windows replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`. The standalone CLI examples below assume this environment is activated. Solving is local and needs no Google service; the separate Forms capture exercise needs Google Sheets, Forms, and Apps Script.

## Commands and experiment sizes

Every destination must be new. Do not reuse an archived or previously completed output folder.

```bash
# Quick reproduction: five teaching cases, grouped encoding only.
.venv/bin/python experiments/run.py experiments/output/quick --teaching-only

# One-seed comparison: five teaching cases plus 12 offers with two encodings.
.venv/bin/python experiments/run.py experiments/output/seed11 --seeds 11 --seconds 2

# Full default design: five teaching cases plus 36 offers with two encodings.
.venv/bin/python experiments/run.py experiments/output/full

# Optional longer comparison, kept separate from the default experiment.
.venv/bin/python experiments/run.py experiments/output/longer --seeds 11 22 33 --seconds 10
```

| Command | Generated offers | Generated solves | Teaching solves | Rows in results.csv |
| --- | ---: | ---: | ---: | ---: |
| Teaching only | 0 | 0 | 5 | 5 |
| One seed | 12 | 24 | 5 | 29 |
| Default three seeds | 36 | 72 | 5 | 77 |

`output` is the required destination argument. `--seeds` accepts one or more distinct integer instance seeds, default `11 22 33`. `--seconds` defaults to 2 and must be positive and finite; it limits each generated solve separately, rather than the pair's combined time. `--teaching-only` skips all generated offers. The five teaching solves always have a ten-second search limit, independent of `--seconds`. The script does not expose encoding, worker, solver-seed, or first-solution switches: it uses solver seed 42, one worker, and optimization through the limit or an earlier proof. Search limits exclude input loading, model building, auditing, and exports, so they are not total execution-time limits.

## Experiment A: five teaching cases

These are generated from `teaching_cases()` in `source/src/coursegrid_studio/examples.py`; the runner writes its own inputs rather than reading the distributed workbooks.

| Case | Controlled feature | Expected status | Objective | Additional evidence |
| --- | --- | --- | ---: | --- |
| 01-start | Joint staffing and time preference | OPTIMAL | 0 | I1 teaches INTRO in Monday period 2; choosing I2 would incur weighted staffing cost 2. |
| 02-resources | Room capacities, multi-period sessions, clock breaks, fixed rules, loads, and contiguous workshop | OPTIMAL | 5 | Staffing cost 1 plus time cost 4; no idle periods. |
| 03-gap-off | Reviewed intake with zero idle-period penalty | OPTIMAL | 0 | I1's END is in period 4, leaving two idle periods after START in period 1. |
| 04-gap-on | Same offer with gap penalty 5 per idle period | OPTIMAL | 3 | END moves to period 2; avoidance charge 3 is preferable to two idle periods costing 10. |
| 05-infeasible | END fixed in blocked period 3 | INFEASIBLE | Not applicable | Diagnostic identifies END's contradictory placement; no timetable or successful audit is expected. |

For feasible cases require `audit=passed`. These cases establish interpretable rule behavior, rather than a large-scale performance benchmark. The quick command records statuses; the expected statuses, costs, and idle counts are asserted by the Python regression tests. See the user guide for the full input descriptions and individual CLI commands.

## Experiment B: factorial grouped/labelled comparison

`make_offer(seed, block_probability, lab_rooms, fixed_sessions)` creates eight courses and a protected feasible timetable. The default design is the Cartesian product of:

| Factor | Levels | Meaning |
| --- | --- | --- |
| Instance seed | 11, 22, 33 | Local Python random generator controlling blocks, preferences, and selected fixed sessions. |
| Block probability | 0.10, 0.55 | Probability of blocking an unprotected instructor/day/period slot. |
| Laboratory count | 1, 2 | Laboratories in addition to the single classroom. |
| Fixed sessions per course | 0, 2, 4 | None, half, or all four session labels have a fixed day and start. |
| Encoding | grouped, labelled | Both encodings solve the same saved input. |

All 12 combinations of the three non-seed instance factors are included for each seed. Cases are named `s<seed>-b<percentage>-l<laboratories>-f<fixed>`, for example `s11-b10-l1-f2`. Enumeration follows seed, block probability, laboratory count, then fixed count. On alternating offers the runner reverses which encoding is solved first. CSV row order therefore does not always place grouped before labelled; compare using case and encoding.

### Generator construction and feasibility

The calendar is Monday–Friday with eight one-hour periods, 07:00–15:00. Four instructors each have daily maximum 4 and weekly minimum and maximum 8. Four groups each contain 20 students with daily maximum 6. There is one classroom of capacity 30 and either one or two labs of capacity 25.

C1–C4 are laboratory courses for G1–G4; C5–C8 are lecture courses for those groups. Every course has four duration-one sessions, open staffing, daily maximum 2, and the consecutive-session rule enabled. Each instructor is eligible for both subjects: laboratory ranks are 1, 2, 3, 4 and lecture ranks are 4, 3, 2, 1. Default objective weights apply; there is no explicit idle-period penalty in this generator.

For instructor index i=0..3, the generator protects lab period i+1 and lecture period `1 + (i+1) % 4` on Monday–Thursday. Assigning that instructor to the corresponding lab/lecture pair places eight meetings without instructor, group, or room overlap, even with one laboratory. Protected slots cannot be blocked. In other slots a random draw decides whether a block is added. A separate random draw adds a preference of penalty 3 with threshold 0.28 when the block branch was not taken; protected slots can still receive preferences. Block probability is therefore not an observed blocked fraction over the whole calendar.

Fixed session labels are sampled from the four sessions. Each selected label fixes the corresponding Monday–Thursday day and the protected start period, leaving room choice open. Four fixed labels make the placement classes fully distinguished. The construction protects feasibility, but the time-limited solver can still report UNKNOWN before finding an incumbent.

Changing an instance seed and changing the solver seed are different operations. Matching instance seeds across factors controls the generator's random sequence, not necessarily identical final preference tables: the block/preference branches depend on the factor setting. Generated input files are the definitive record of each comparison.

### Comparisons and built-in consistency checks

Grouped encoding shares placement choices among interchangeable sessions; labelled encoding gives each session separate choices. Neither encoding changes hard rules or the objective. A reduction in placement variables does not guarantee a reduction in search time.

The runner raises an error if the grouped report's hypothetical labelled count differs from the labelled solve's actual placement count; if actual counts differ for a fully fixed offer; if a generated offer is INFEASIBLE or MODEL_INVALID; or if two proven-optimal encodings have different objectives. A FEASIBLE/UNKNOWN result is permitted. The runner does not demand equal timetables or equal non-certified objectives. A successful script exit therefore does not mean that every comparison proved optimality.

<a name="experiment-c-the-distributed-paired-offer"></a>
<a name="cg-experiment-c-the-distributed-paired-offer"></a>

## Experiment C: the distributed paired offer

`user-guide/examples/06-paired-offer.xlsx` is a separate, supplied eight-course comparison workbook. It is not an additional case loaded by `experiments/run.py`, and the CLI example generator does not recreate it. Preserve the supplied workbook when regenerating examples.

```bash
coursegrid-studio validate --input user-guide/examples/06-paired-offer.xlsx
coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx --output experiments/output/paired-grouped --encoding grouped --seconds 2 --workers 1 --seed 42
coursegrid-studio solve --input user-guide/examples/06-paired-offer.xlsx --output experiments/output/paired-labelled --encoding labelled --seconds 2 --workers 1 --seed 42
```

The workbook has five days, eight periods, four instructors, four groups, eight courses, one classroom, one laboratory, 16 instructor block rows, 40 preference rows, and 16 fixed-session rows. Each course has two fixed sessions. The grouped model has 1,214 placement variables; the labelled count is 2,366. A local grouped verification proved objective 7 (staffing cost 4 plus time cost 3), with audit passed. This is a reference optimum, not a promise that every two-second solve proves it. Compare summary.json and manifest.json in the two output directories, since these standalone commands do not create a combined results.csv.

## Outputs and analysis

A successful runner destination contains `environment.json`, `results.csv`, five teaching directories, and (unless teaching-only) one directory per generated offer. Teaching inputs are `<case>/input.xlsx`; generated offers are `<case>/input/` CSV tables. Solver outputs are under `<case>/grouped/` and, for generated offers, `<case>/labelled/`.

Each solver directory contains summary.json and manifest.json. An audited solution also produces assignments.csv and timetable.csv, timetable.xlsx, and timetable.html. Diagnose and solves without meetings produce diagnostic.txt; this necessary-condition diagnostic is not a substitute for solver certification. The manifest records the input hash, installed environment, mode, options, and status. Top-level environment.json records Python, platform, application, OR-Tools and openpyxl versions, seeds, limits, workers, and factor levels. It does not record CPU details or every transitive dependency; retain machine information, the source commit, and an installed dependency listing separately for paper-quality timing comparisons.

All results.csv columns are:

| Columns | Interpretation |
| --- | --- |
| case, seed, block_probability, lab_rooms, fixed_sessions, encoding | Comparison keys and factor values; non-applicable teaching factors are blank. |
| status | OPTIMAL proves minimum cost; FEASIBLE has an incumbent without proof; UNKNOWN has no incumbent within the limit; INFEASIBLE proves no timetable; MODEL_INVALID indicates a model error. |
| placement_variables, labelled_placement_variables | Actual placement-variable count and the hypothetical labelled count; these exclude other model variables. |
| objective, bound | Incumbent objective and best minimization lower bound. A missing incumbent has a blank objective. |
| subject_cost, time_cost, idle_periods, gap_cost | Audited objective components and unweighted idle-period count. These are blank when no timetable was audited. Subject/time weights and per-instructor gap penalties must be considered when reconstructing the total. |
| audit | `passed` for exported audited solutions; blank when no solution was audited. |
| build_seconds, first_seconds, search_seconds | Model-build duration, callback time to the first incumbent, and CP-SAT search duration; first_seconds is blank without an incumbent. These do not include all I/O or export time. |

For the paper's model-size comparisons, pair placement counts by case and encoding. For solution-quality comparisons use status, objective, bound, and audit together. For performance comparisons use build_seconds, first_seconds, and search_seconds, reporting unsuccessful searches rather than silently dropping them. Teaching-case tables are supported by their status/cost/audit rows. This repository does not supply the paper manuscript or numbered table mapping, so no specific paper table number can be verified from these files alone.

## Preservation, limitations, and troubleshooting

No archived paper-results dataset is supplied as tracked experiment input. Existing `experiments/output/` folders are ignored local verification outputs, not automatically the paper's reported results. Preserve them and use a fresh subdirectory for each new measurement. No empirical workbook is part of the public synthetic experiment design.

The workflow refuses existing destinations. The runner stages a complete experiment in a temporary sibling directory and publishes it only when successful; an exception removes the staged experiment. Review terminal errors rather than assuming a partial destination contains valid results. Use a different folder for retries. If imports fail, install the package in the interpreter used for the command. If a version check fails, use the documented source/version. Increase `--seconds` for a separately labelled sensitivity experiment when results are UNKNOWN or FEASIBLE; do not overwrite the default experiment. Time limits, CPU performance, Python/OR-Tools versions, and solver settings affect timings and incumbents.

The shared template contains a runnable synthetic case for direct input and Forms intake; it is a preparation workflow, not an additional paper benchmark case. Regression-only variants (two interchangeable sessions, Spanish CSV, stale reviews, clock-break conflicts, and cancellation) are documented in [source/README.md](../source/README.md#cg-regression-experiments-and-coverage).

## Complete scenario checklist

For each requested seed, the runner executes the following 12 offer cases, with both encodings for each row. The three default seeds therefore each receive this whole checklist, rather than a different subset of factors.

| Case suffix | Block probability | Labs | Fixed sessions per course | Fixed rows in offer |
| --- | ---: | ---: | ---: | ---: |
| b10-l1-f0 | 0.10 | 1 | 0 | 0 |
| b10-l1-f2 | 0.10 | 1 | 2 | 16 |
| b10-l1-f4 | 0.10 | 1 | 4 | 32 |
| b10-l2-f0 | 0.10 | 2 | 0 | 0 |
| b10-l2-f2 | 0.10 | 2 | 2 | 16 |
| b10-l2-f4 | 0.10 | 2 | 4 | 32 |
| b55-l1-f0 | 0.55 | 1 | 0 | 0 |
| b55-l1-f2 | 0.55 | 1 | 2 | 16 |
| b55-l1-f4 | 0.55 | 1 | 4 | 32 |
| b55-l2-f0 | 0.55 | 2 | 0 | 0 |
| b55-l2-f2 | 0.55 | 2 | 2 | 16 |
| b55-l2-f4 | 0.55 | 2 | 4 | 32 |

The complete case identifier prefixes a row with `s11-`, `s22-`, or `s33-` for the default design. For example, the final default case is `s33-b55-l2-f4`.

## Verification and objective interpretation

The teaching cases and one-seed design provide quick functional checks. Local verification outputs belong under output/ and are excluded from Git; they are not the paper's archived evidence. Use the full three-seed command for the complete design.

To reconstruct an audited objective use `subject_weight * subject_cost + time_weight * time_cost + gap_cost`. Do not add idle_periods directly to the objective. Timings and incomplete-search results depend on the machine and limit. Inspect status, bound, and audit with the objective.

---

Part of the [CourseGrid Studio](https://github.com/agarciam/coursegrid-studio) project.

Developed by Andrés García.

See the main repository for licensing and citation information.
