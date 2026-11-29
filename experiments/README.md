# CourseGrid Studio experiments

Start with the five teaching cases to check how individual scheduling rules behave. To compare the grouped and labelled encodings, run the factorial experiment or try the standalone workbook.

| Experiment | What you run | What you learn |
| --- | --- | --- |
| A. Teaching cases | Five small cases, grouped encoding | How constraints and penalties affect feasibility and cost |
| B. Factorial comparison | Two encodings on each generated input | How blocking, lab availability, and fixed sessions affect model size and search |
| C. Paired workbook | Two standalone solves on workbook 06 | How to compare encodings on a single distributed example |

[run.py](run.py) runs A and B. [offers.py](offers.py) generates the inputs for B. For workbook descriptions, individual solve commands, solver statuses, and objective rules, use the contents of the [user guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1).

## Environment and version

Follow [Install from source](../source/README.md#install-from-source) for CourseGrid Studio **2.1.0**, Python **3.12**, and the [pinned dependencies](../source/packaging/runtime-constraints.txt). Activate the virtual environment and run all commands from the **repository root**. The experiments run locally on Linux and Windows without Google services.

<a id="experiment-commands-and-sizes" name="experiment-commands-and-sizes"></a>

## Commands and experiment sizes

**Start with the teaching cases.**

```bash
python experiments/run.py experiments/output/quick --teaching-only
```

**Add a paired comparison for one instance seed.**

```bash
python experiments/run.py experiments/output/seed11 --seeds 11 --seconds 2
```

**Run the full default design.**

```bash
python experiments/run.py experiments/output/full
```

**Repeat with a longer search limit.**

```bash
python experiments/run.py experiments/output/longer --seeds 11 22 33 --seconds 10
```

| Design | Generated offers | Generated solves | Teaching solves | Rows in `results.csv` |
| --- | ---: | ---: | ---: | ---: |
| Teaching only | 0 | 0 | 5 | 5 |
| One seed | 12 | 24 | 5 | 29 |
| Default three seeds | 36 | 72 | 5 | 77 |

The first argument is the output directory. Choose a **new directory for every run**. The runner stages results and publishes the destination after successful completion, preserving earlier runs.

- **Instance seeds.** `--seeds` accepts distinct integers and defaults to `11 22 33`. These seeds control input generation.
- **Search limit.** `--seconds` accepts a positive, finite value and defaults to 2 seconds per generated solve. Each teaching solve has a 10-second limit. Loading, model construction, auditing, and export take additional time.
- **Solver settings.** Every solve uses solver seed 42 and one worker. Optimization continues after the first solution, subject to the search limit. The runner provides no additional search or encoding switches.

## Experiment A: five teaching cases

The runner builds these cases with `teaching_cases()` in [examples.py](../source/src/coursegrid_studio/examples.py) and solves each with grouped encoding. The distributed workbooks 01–05 are available for individual use.

| Case | Reference status | Reference objective |
| --- | --- | ---: |
| 01-start | OPTIMAL | 0 |
| 02-resources | OPTIMAL | 5 |
| 03-gap-off | OPTIMAL | 0 |
| 04-gap-on | OPTIMAL | 3 |
| 05-infeasible | INFEASIBLE | Not applicable |

For each feasible result, expect `audit=passed`. The runner records the results. The [Python regression tests](../source/tests/test_workflow.py) check the expected statuses, costs, and idle-period counts. These small cases illustrate rule behavior. Use the user guide for a walkthrough of each workbook.

## Experiment B: factorial grouped/labelled comparison

For each instance seed, `make_offer(seed, block_probability, lab_rooms, fixed_sessions)` generates 12 offers. The runner saves each input and solves it twice, once per encoding.

| Factor | Levels |
| --- | --- |
| Instance seed | 11, 22, 33 by default; configurable with `--seeds` |
| Block probability | 0.10, 0.55 |
| Laboratories, in addition to one classroom | 1, 2 |
| Fixed session labels per course | 0, 2, 4 |
| Encoding | grouped, labelled on the same saved input |

### Complete scenario checklist

Each seed covers 2 block probabilities × 2 lab counts × 3 fixed-label counts. With eight courses, fixing 0, 2, or 4 labels per course gives 0, 16, or 32 fixed rows per offer. See [Commands and experiment sizes](#experiment-commands-and-sizes) for total solve counts.

Cases follow the pattern `s<seed>-b<percentage>-l<labs>-f<fixed>`. For example, `s11-b10-l1-f2` uses seed 11, block probability 0.10, one lab, and two fixed labels per course. The runner generates cases in that factor order. The final default case is `s33-b55-l2-f4`.

### Generator construction and feasibility

| Resource | Configuration |
| --- | --- |
| Calendar | Five days, each with eight hourly periods from 07:00 to 15:00 |
| Courses | Eight courses for G1–G4. C1–C4 are labs and C5–C8 are lectures. Each course has four one-period sessions, with at most two per day. Sessions on the same day must be consecutive. |
| Instructors | Four instructors, each teaching exactly eight periods per week and at most four per day. Staffing is open. All four are eligible for both subjects, with ranks 1–4 for labs and 4–1 for lectures. |
| Groups and rooms | Four groups of 20 students, each with a six-period daily maximum. The classroom seats 30 and each lab seats 25. |
| Objective | Default weights, with no gap penalty configured |

**How the generator preserves feasibility.** From Monday through Thursday, instructor `i` (indexed 0–3) has two periods protected from blocking: lab period `i+1` and lecture period `1 + (i+1) % 4`. Together these slots allow a feasible assignment even with one lab. Selected fixed labels receive their protected day and start period, leaving the room open. Fixing all four labels makes every session distinct.

**How randomness enters.** The block probability applies to unprotected slots, so the observed blocked fraction across the full calendar can differ from the factor value. When a slot is not blocked, a separate random draw with threshold 0.28 can add a preference cost of 3, including on protected slots. Changing a factor can change the preference tables even with the same instance seed. Use the saved input to identify the pair being compared.

### Comparisons and built-in consistency checks

The runner alternates which encoding runs first. Match both rows by `case` and use `encoding` to identify each result. CSV row order can vary within a pair.

The runner raises an error if any of the following occur:

- The grouped run’s hypothetical labelled placement count differs from the labelled run’s actual count.
- The actual placement counts differ when all four sessions are fixed.
- Either generated solve returns `INFEASIBLE` or `MODEL_INVALID`.
- Both encodings prove optimality but return different objective values.

A time-limited search can return `FEASIBLE` or `UNKNOWN` even though the generator preserves a feasible assignment. The two encodings may produce different timetables or different objective values when optimality is unproven. A smaller placement count does not guarantee a faster solve.

## Experiment C: the distributed paired offer

Use [06-paired-offer.xlsx](../user-guide/examples/06-paired-offer.xlsx) for a standalone comparison. Follow **06: Compare grouped and labelled encodings** in the user guide for commands and reference results. The two solves produce separate reports. Only the runner produces a combined `results.csv`.

Keep the supplied workbook. Neither the runner nor the CLI example generator recreates it.

## Outputs and analysis

```text
OUTPUT/
├── environment.json
├── results.csv
├── <teaching-case>/
│   ├── input.xlsx
│   └── grouped/
└── <generated-case>/          # omitted with --teaching-only
    ├── input/                # CSV tables
    ├── grouped/
    └── labelled/
```

Start with `results.csv` to compare runs. Use `environment.json` for the software versions, seeds, limits, worker count, and factor levels. Each encoding directory contains its workflow reports and any audited timetable exports.

| Columns in `results.csv` | How to read them |
| --- | --- |
| `case` | Teaching-case name or generated offer identifier. Use it to pair the two encodings of the same input. |
| `seed` | Instance-generation seed; blank for teaching cases. This is distinct from the solver seed, which is always 42. |
| `block_probability` | Probability of blocking an unprotected instructor time slot: 0.10 or 0.55. It is not the observed blocked fraction; blank for teaching cases. |
| `lab_rooms` | Number of laboratories, excluding the classroom: 1 or 2. Blank for teaching cases. |
| `fixed_sessions` | Number of fixed session labels per course: 0, 2, or 4. Blank for teaching cases. |
| `encoding` | Model used for this solve: `grouped` or `labelled`. Teaching cases use `grouped` only. |
| `status` | CP-SAT result, such as `OPTIMAL`, `FEASIBLE`, `UNKNOWN`, or `INFEASIBLE`. Interpret the objective and bound together with this status. |
| `placement_variables` | Actual number of session-placement variables in this model; excludes instructor-selection and other auxiliary variables. |
| `labelled_placement_variables` | Placement count the same input would have with individually labelled sessions. The runner checks it against the labelled solve’s actual count. |
| `objective` | Total cost of the best timetable found; lower is better. Blank if no timetable was found. |
| `bound` | Best lower bound on the minimum cost. Equality with the objective establishes optimality; blank when the solver status does not provide a bound. |
| `subject_cost` | Audited staffing cost before applying `subject_weight`, summed once per assigned course. Blank without an audited timetable. |
| `time_cost` | Audited placement-preference cost before applying `time_weight`, summed over occupied periods. Blank without an audited timetable. |
| `idle_periods` | Total unoccupied catalogue periods between each instructor’s first and last class on the same day. This is a count, not a cost; blank without an audited timetable. |
| `gap_cost` | Audited cost of idle periods, using each instructor’s configured gap penalty. No subject/time weight applies; blank without an audited timetable. |
| `audit` | `passed` when the decoded timetable satisfies the audit and its recomputed cost matches the solver objective. Blank when no timetable was audited. |
| `build_seconds` | Elapsed time to construct the CP-SAT model, excluding input loading and validation. |
| `first_seconds` | Solver callback wall time at the first solution, measured from search start. Blank if no solution was found. |
| `search_seconds` | CP-SAT wall time for the search, including improvements after the first solution. Excludes model construction, audit, and export. |

Include unsuccessful searches in comparisons. For each case, report placement counts and all three timing measures alongside status, bounds, and costs.

## Verification and limitations

Machine performance, software versions, and search limits can affect timings and incomplete-search results. For reproducible comparisons, retain the source commit, CPU and machine details, and installed dependency list alongside the outputs. The runner records only part of this information.

[Project overview, license, and citation](../README.md) · Developed by Andrés García.
