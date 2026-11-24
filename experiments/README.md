# Run scheduling experiments

Install the Python package from the [source setup](../source/README.md). Run these commands from the repository root. On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```bash
.venv/bin/python experiments/run.py experiments/output/examples --teaching-only
.venv/bin/python experiments/run.py experiments/output/one-seed --seeds 11 --seconds 2
.venv/bin/python experiments/run.py experiments/output/full
```

Choose a fresh output path for each command. The first command runs five examples.

| Example | Rule to inspect | Expected result |
| --- | --- | --- |
| `01-start` | Instructor assignment and a preferred time | `OPTIMAL`, cost 0 |
| `02-resources` | Room capacity, fixed starts and a workshop spanning two periods | `OPTIMAL`, cost 5 |
| `03-gap-off` | Idle periods with a zero penalty | `OPTIMAL`, cost 0 |
| `04-gap-on` | Idle periods when a penalty applies | `OPTIMAL`, cost 3 |
| `05-infeasible` | A fixed class in a blocked slot | `INFEASIBLE` |

The second command also generates 12 synthetic offers using one seed. The full run uses seeds `11`, `22` and `33` for a total of 36 offers. Each offer has eight courses with four sessions per course. The cases vary the availability block probability (`0.10` or `0.55`), number of laboratories (one or two), and number of fixed sessions per course (zero, two or four). Each offer runs with both the `grouped` and `labelled` session settings. `--seconds` sets the search limit per run of a generated offer.

Each run saves its input and summary. When a run finds a timetable, it also exports the schedule and records the audit. In `results.csv`, compare `status`, `objective`, `bound`, `placement_variables` and `search_seconds`. An `OPTIMAL` result proves the lowest cost for that input. A `FEASIBLE` result gives a valid schedule with optimality still open. Check `environment.json` for the seeds, limits and dependency versions used in that run.

## Version and paper outputs

Use CourseGrid Studio 2.1.0 from this tree, Python 3.12, OR-Tools 9.15.6755 and openpyxl 3.1.5 with source/packaging/runtime-constraints.txt. The runner records installed versions in environment.json. The quick check is the teaching-only command above; the full run compares 36 offers with two encodings (72 runs), plus five teaching cases. Solver seed is 42, one worker, with a two-second search limit per generated run and ten seconds per teaching case. Alternating encoding order reduces order effects.

The paper comparisons use results.csv: placement_variables and labelled_placement_variables support model-size comparisons; status, objective and bound support solution-quality comparisons; build_seconds, first_seconds and search_seconds support timing comparisons. Per-case summary.json and exported timetables provide audit evidence. Machine speed and time limits can change timing and feasible objectives.

No archived paper results were supplied in the experiments directory. Do not treat new runs as the reported results. Store new runs under experiments/output/ in a fresh directory; the runner refuses existing destinations. Historical build outputs remain in source/.build-cache.
