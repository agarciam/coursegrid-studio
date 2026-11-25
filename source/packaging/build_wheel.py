"""Build a wheel from a temporary source tree, leaving editable sources untouched."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[2]


def stage(destination):
    """Stage only package inputs; omit caches, test outputs and release assets."""
    for name in ('pyproject.toml', 'README.md', 'LICENSE', 'CITATION.cff'):
        shutil.copy2(REPO / name, destination / name)
    shutil.copytree(REPO / 'source' / 'src' / 'coursegrid_studio',
                    destination / 'source' / 'src' / 'coursegrid_studio',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--no-build-isolation', action='store_true',
                        help='Use build tools already available to this interpreter')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='coursegrid-wheel-') as directory:
        staging = Path(directory)
        stage(staging)
        command = [sys.executable, '-m', 'pip', 'wheel', '--no-deps']
        if args.no_build_isolation:
            command.append('--no-build-isolation')
        subprocess.run([*command, '--wheel-dir', str(output), str(staging)], check=True)


if __name__ == '__main__':
    main()
