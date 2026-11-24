"""Command-line access to the same operations available in the desktop."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import signal
import sys
from threading import Event

from . import __version__
from .examples import generate_examples
from .model import Options
from .workflow import exit_status, run


@contextmanager
def _interrupt(event):
    def stop(_signal, _frame):
        event.set()

    previous = signal.signal(signal.SIGINT, stop)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


def _input_options(parser, output=True):
    parser.add_argument("--input", "--entrada", required=True, type=Path, help="XLSX workbook or CSV folder")
    if output:
        parser.add_argument("--output", "--salida", type=Path, default=Path("output"), help="New results folder")


def _solve_options(parser):
    parser.add_argument("--seconds", "--segundos", type=float, default=60, help="Search limit in seconds")
    parser.add_argument("--workers", "--trabajadores", type=int, default=1, help="CP-SAT workers")
    parser.add_argument("--seed", "--semilla", type=int, default=42, help="CP-SAT seed")
    parser.add_argument("--first", "--primera-solucion", action="store_true", help="Stop after the first incumbent")
    parser.add_argument("--encoding", choices=("grouped", "labelled"), default="grouped")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    # Accept a compact option-only invocation in addition to subcommands.
    option_only = bool(args and args[0].startswith("-") and args[0] not in ("--help", "-h", "--version"))
    if option_only:
        command = "solve"
        for flag, action in (("--validar", "validate"), ("--diagnosticar", "diagnose")):
            if flag in args:
                command = action
                args.remove(flag)
        args.insert(0, command)
    parser = argparse.ArgumentParser(prog="coursegrid-studio", description="Assign instructors and build weekly timetables.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="action", required=True)
    solve_parser = sub.add_parser("solve", help="Solve and export an audited timetable")
    _input_options(solve_parser)
    _solve_options(solve_parser)
    for action, help_text in (("validate", "Check syntax, references and intake decisions"),
                              ("diagnose", "Check necessary calendar and load bounds")):
        mode_parser = sub.add_parser(action, help=help_text)
        _input_options(mode_parser, output=action == "diagnose" or option_only)
        if option_only:
            _solve_options(mode_parser)
    example = sub.add_parser("examples", help="Generate synthetic input workbooks and a template")
    example.add_argument("output", type=Path)
    parsed = parser.parse_args(args)
    try:
        if parsed.action == "examples":
            generate_examples(parsed.output)
            print(f"Examples written to {parsed.output}.")
            return 0
        options = Options()
        cancel = Event()
        if parsed.action == "solve":
            options = Options(parsed.seconds, parsed.seed, parsed.workers, parsed.encoding == "grouped", parsed.first)
            with _interrupt(cancel):
                report = run(parsed.input, parsed.output, options=options, cancel=cancel, progress=print)
        else:
            report = run(parsed.input, getattr(parsed, "output", None), mode=parsed.action, progress=print)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return exit_status(report)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
