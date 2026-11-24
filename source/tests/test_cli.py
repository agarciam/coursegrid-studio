"""Exercise Solve command routing, options, through the CLI."""
import json
from pathlib import Path

import pytest

from coursegrid_studio.cli import main

EXAMPLE = Path(__file__).resolve().parents[2] / 'user-guide/examples/01-start.xlsx'


@pytest.mark.parametrize('prefix', [('solve',), ()])
def test_solve_command(tmp_path, capsys, prefix):
    output = tmp_path / 'result'
    assert main([*prefix, '--entrada', str(EXAMPLE), '--salida', str(output),
                 '--segundos', '2', '--trabajadores', '1', '--semilla', '7',
                 '--encoding', 'labelled', '--primera-solucion']) == 0
    summary = json.loads((output / 'summary.json').read_text())
    manifest = json.loads((output / 'manifest.json').read_text())
    assert (summary['status'], summary['objective'], summary['audit']) == ('OPTIMAL', 0, 'passed')
    assert manifest['mode'] == 'solve'
    assert manifest['options']['seed'] == 7
    assert manifest['options']['grouped'] is False
    assert manifest['options']['first'] is True


def test_help_advertises_solve(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(['--help'])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert '{solve,validate,diagnose,examples}' in help_text
