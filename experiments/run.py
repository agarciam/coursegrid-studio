"""Run scheduling experiments and save auditable results for each scenario."""
import argparse
from itertools import product
from pathlib import Path

from offers import make_offer
from coursegrid_studio import __version__
from coursegrid_studio.examples import teaching_cases
from coursegrid_studio.inputs import validate_options
from coursegrid_studio.model import Options
from coursegrid_studio.outputs import new_directory, write_csv, write_inputs, write_json
from coursegrid_studio.workflow import environment, run

COLUMNS = ("case", "seed", "block_probability", "lab_rooms", "fixed_sessions", "encoding",
           "status", "placement_variables", "labelled_placement_variables", "objective", "bound",
           "subject_cost", "time_cost", "idle_periods", "gap_cost", "audit",
           "build_seconds", "first_seconds", "search_seconds")


def _record(name, report, **metadata):
    return dict(case=name, **metadata, **{field: report.get(field) for field in COLUMNS if field in report})


def experiment(destination, seeds=(11, 22, 33), seconds=2, *, teaching_only=False, progress=print):
    """Save inputs and full solver outputs for each scenario in a new folder."""
    if __version__ != "2.1.0":
        raise ValueError("The paper experiments require CourseGrid Studio 2.1.0.")
    validate_options(seconds, 42, 1)
    if not seeds or len(seeds) != len(set(seeds)):
        raise ValueError("Supply one or more distinct instance seeds.")
    block_probabilities = (.10, .55)
    lab_counts = (1, 2)
    fixed_counts = (0, 2, 4)
    records = []
    with new_directory(Path(destination)) as staging:
        write_json(staging / "environment.json", dict(
            **environment(), search_seconds=seconds, solver_seed=42, workers=1, instance_seeds=list(seeds),
            teaching_search_seconds=10, teaching_only=teaching_only,
            block_probabilities=block_probabilities, lab_rooms=lab_counts, fixed_sessions_per_course=fixed_counts))
        for name, tables in teaching_cases().items():
            directory = staging / name
            directory.mkdir()
            source = directory / "input.xlsx"
            write_inputs(source, tables)
            report = run(source, directory / "grouped", options=Options(seconds=10))
            records.append(_record(name, report, encoding="grouped"))
            progress(f"{name} {report['status']}")

        if not teaching_only:
            scenarios = product(seeds, block_probabilities, lab_counts, fixed_counts)
            for index, (seed, probability, labs, fixed) in enumerate(scenarios):
                name = f"s{seed}-b{round(probability * 100)}-l{labs}-f{fixed}"
                directory = staging / name
                directory.mkdir()
                source = directory / "input"
                write_inputs(source, make_offer(seed, probability, labs, fixed))
                pair = {}
                for grouped in ((True, False) if index % 2 == 0 else (False, True)):
                    encoding = "grouped" if grouped else "labelled"
                    report = run(source, directory / encoding, options=Options(seconds=seconds, grouped=grouped))
                    pair[encoding] = report
                    records.append(_record(name, report, seed=seed, block_probability=probability,
                                           lab_rooms=labs, fixed_sessions=fixed, encoding=encoding))
                grouped, labelled = pair["grouped"], pair["labelled"]
                if grouped["labelled_placement_variables"] != labelled["placement_variables"]:
                    raise RuntimeError(f"{name}: labelled placement counts disagree.")
                if fixed == 4 and grouped["placement_variables"] != labelled["placement_variables"]:
                    raise RuntimeError(f"{name}: fully fixed placement counts disagree.")
                if any(r["status"] in ("INFEASIBLE", "MODEL_INVALID") for r in pair.values()):
                    raise RuntimeError(f"{name}: inconsistent status for a protected feasible offer.")
                if all(r["status"] == "OPTIMAL" for r in pair.values()) and grouped["objective"] != labelled["objective"]:
                    raise RuntimeError(f"{name}: certified objectives disagree.")
                progress(f"{name} {grouped['status']} / {labelled['status']}")
        write_csv(staging / "results.csv", COLUMNS, records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New results folder")
    parser.add_argument("--seconds", type=float, default=2, help="Search limit per paired run")
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33], help="Synthetic offer seeds")
    parser.add_argument("--teaching-only", action="store_true", help="Run the five small examples only")
    args = parser.parse_args()
    try:
        experiment(args.output, args.seeds, args.seconds, teaching_only=args.teaching_only,
                   progress=lambda message: print(message, flush=True))
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(1, f"Experiment failed. {error}\n")
    print(f"Results written to {args.output / 'results.csv'}.")


if __name__ == "__main__":
    main()
