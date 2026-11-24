"""Shared application workflow for the command line, desktop and experiments."""
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
import platform

from . import __version__
from .audit import audit
from .diagnostics import diagnose
from .inputs import prepare, validate_options
from .model import Options, solve
from .outputs import write_outputs
from .tables import read_tables


def environment():
    return dict(python=platform.python_version(), platform=platform.platform(),
                coursegrid_studio=__version__, ortools=version("ortools"), openpyxl=version("openpyxl"))


def run(source, destination=None, *, mode="solve", options=Options(), cancel=None, progress=lambda _: None):
    """Load and validate the input, then optionally solve or diagnose and export."""
    validate_options(options.seconds, options.seed, options.workers)
    progress("Reading and validating input.")
    tables, digest = read_tables(source)
    problem = prepare(tables)
    if mode == "validate":
        return dict(status="VALIDATED", courses=len(problem.courses), instructors=len(problem.instructors),
                    review_exceptions=list(problem.review_exceptions))
    if mode not in ("solve", "diagnose"):
        raise ValueError(f"Unknown action {mode!r}.")
    if destination is None:
        raise ValueError("Choose an output folder.")
    if Path(destination).exists():
        raise FileExistsError(f"Choose a new output folder. {destination} already exists.")
    result = None
    if mode == "solve":
        progress("Building the model and searching with CP-SAT.")
        result = solve(problem, options, cancel)
        report = dict(result.report)
        if result.meetings:
            progress("Auditing the timetable and objective.")
            report.update(audit(problem, result))
            report["assignments"] = result.instructors
    else:
        report = dict(status="DIAGNOSED")
    if result is None or not result.meetings:
        progress("Checking necessary capacity bounds.")
        report["diagnostics"] = diagnose(problem)
    report["review_exceptions"] = list(problem.review_exceptions)
    report["weights"] = dict(subject=problem.subject_weight, time=problem.time_weight)
    manifest = dict(environment=environment(), input_sha256=digest, mode=mode,
                    options=asdict(options), status=report["status"])
    progress("Writing results.")
    write_outputs(destination, problem, result, report, manifest)
    return report


def exit_status(report):
    if report.get("cancelled"):
        return 130
    if report["status"] == "MODEL_INVALID":
        return 1
    if report["status"] in ("INFEASIBLE", "UNKNOWN") or report.get("diagnostics"):
        return 2
    return 0
