"""Exercise English-only command routing and option handling."""
import json
from pathlib import Path

import pytest

from coursegrid_studio.cli import main

EXAMPLE = Path(__file__).resolve().parents[2] / 'user-guide/examples/01-start.xlsx'


@pytest.mark.parametrize('prefix', [('solve',), ()])
@pytest.mark.parametrize('encoding', ['grouped', 'labelled'])
def test_solve_command(tmp_path, prefix, encoding):
    output = tmp_path / 'result'
    assert main([*prefix, '--input', str(EXAMPLE), '--output', str(output),
                 '--seconds', '2', '--workers', '1', '--seed', '7',
                 '--encoding', encoding, '--first']) == 0
    summary = json.loads((output / 'summary.json').read_text())
    manifest = json.loads((output / 'manifest.json').read_text())
    assert (summary['status'], summary['objective'], summary['audit']) == ('OPTIMAL', 0, 'passed')
    assert manifest['mode'] == 'solve'
    assert manifest['options']['seed'] == 7
    assert manifest['options']['grouped'] is (encoding == 'grouped')
    assert manifest['options']['first'] is True


def test_help_advertises_solve(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(['--help'])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert '{solve,validate,diagnose,examples}' in help_text


SPANISH_FLAGS = ('--entrada', '--salida', '--segundos', '--trabajadores',
                 '--semilla', '--primera-solucion', '--validar', '--diagnosticar')


@pytest.mark.parametrize('command', [None, 'solve', 'validate', 'diagnose'])
@pytest.mark.parametrize('flag', SPANISH_FLAGS)
def test_spanish_flags_rejected(command, flag, capsys):
    args = ([command] if command else []) + ['--input', str(EXAMPLE), flag]
    with pytest.raises(SystemExit) as stopped:
        main(args)
    assert stopped.value.code == 2
    error = capsys.readouterr().err
    assert 'unrecognized arguments' in error and flag in error


@pytest.mark.parametrize('command', ['validar', 'diagnosticar'])
def test_spanish_commands_rejected(command, capsys):
    with pytest.raises(SystemExit) as stopped:
        main([command, '--input', str(EXAMPLE)])
    assert stopped.value.code == 2
    assert 'invalid choice' in capsys.readouterr().err


@pytest.mark.parametrize('prefix', [(), ('solve',), ('validate',), ('diagnose',), ('examples',)])
def test_help_is_english(prefix, capsys):
    with pytest.raises(SystemExit) as stopped:
        main([*prefix, '--help'])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert not any(flag in help_text for flag in SPANISH_FLAGS)
    if prefix and prefix[0] != 'examples':
        assert '--input' in help_text


def test_examples_generate_one_shared_template(tmp_path):
    destination = tmp_path / 'examples'
    assert main(['examples', str(destination)]) == 0
    assert {path.name for path in destination.iterdir()} == {
        '01-start.xlsx', '01-start-csv', '02-resources.xlsx',
        '03-gap-off.xlsx', '04-gap-on.xlsx', '05-infeasible.xlsx', 'template.xlsx', 'template_spanish.xlsx',
    }
