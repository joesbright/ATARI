"""Tests for the calibration check (issue #52): after 1GC, each split is rated
OK, SUSPECT or FAILED; all are imaged, but only OK splits go into the deep
image. The cases are taken from real splits of the 2026-11 campaigns."""
import json
import os
import subprocess
import sys

import pytest

from atari import calibration_check, fgc, write_casa_scripts, write_wsclean_scripts


def fluxscale_result(gain='0038+416', flux=0.4, err=0.01):
    # The shape of CASA 6.6's fluxscale return value (checked on 2026-09-23
    # p060 spw0): one entry per transfer field, one per spw inside it, with
    # -1 for spws that have no solutions.
    return {'1': {'0': {'fluxd': [flux, 0, 0, 0], 'fluxdErr': [err, 0, 0, 0], 'numSol': [37, 0, 0, 0]},
                  '1': {'fluxd': [-1] * 4, 'fluxdErr': [-1] * 4, 'numSol': [-1] * 4},
                  'fieldName': gain, 'fitFluxd': flux},
            'freq': [1.5e9, -1, -1, -1], 'spwID': [0, 1, 2, 3]}


def facts(**changes):
    out = {'target': 'AT2026yeh', 'gain_cal': '0038+416', 'tables_missing': [],
           'fluxscale': fluxscale_result(), 'target_flags': {'flagged': 50.0, 'total': 100.0}}
    out.update(changes)
    return out


@pytest.mark.parametrize('case, expected, reason', [
    # Good calibration.
    (facts(), 'OK', ''),
    # 09-11 2.7 GHz: the script stopped before writing anything.
    (None, 'FAILED', 'did not finish'),
    # 09-11 2.7 GHz: almost no data, so no G0 table.
    (facts(tables_missing=['3c286.G0']), 'FAILED', '3c286.G0'),
    # 09-14 5 GHz: fluxscale found no gain-calibrator solutions and returned False.
    (facts(fluxscale=False), 'FAILED', 'no flux density for 0038+416'),
    (facts(fluxscale=fluxscale_result(gain='3C147')), 'FAILED', 'no flux density for 0038+416'),
    # 09-18 9 GHz: applycal flagged the whole target.
    (facts(target_flags={'flagged': 100.0, 'total': 100.0}), 'FAILED', '100.0% of AT2026yeh flagged'),
    (facts(target_flags=None), 'FAILED', 'flags'),
    # 09-23 1.5 GHz: RFI gives a low SNR and leaves 97.9% of the target
    # flagged, though the calibration is good. Suspect, for a person to judge.
    (facts(fluxscale=fluxscale_result(flux=0.374, err=0.0793),
           target_flags={'flagged': 97.9, 'total': 100.0}), 'SUSPECT', 'SNR 4.7'),
    # p082 10-14 spw3: the gain calibrator "is" 404 Jy.
    (facts(fluxscale=fluxscale_result(flux=403.8, err=27.0)), 'SUSPECT', '403.8 Jy'),
    (facts(fluxscale=fluxscale_result(flux=0.01, err=0.0001)), 'SUSPECT', '0.01 Jy'),
])
def test_rate(case, expected, reason):
    status, why = calibration_check.rate(case)[:2]
    assert status == expected
    assert reason in why


def make_split(obs, name, split_facts):
    split = obs / name
    (split / 'CALIBRATION_TABLES').mkdir(parents=True)
    (split / '1GC.py').write_text('# calibration\n')
    if split_facts is not None:
        (split / 'CALIBRATION_TABLES' / calibration_check.FACTS).write_text(json.dumps(split_facts))
    return str(split / (name + '.ms'))


@pytest.fixture
def obs(tmp_path):
    make_split(tmp_path, 'AT2026yeh_spw0', facts())
    make_split(tmp_path, 'AT2026yeh_spw1', facts(fluxscale=fluxscale_result(flux=0.374, err=0.0793)))
    make_split(tmp_path, 'AT2026yeh_spw2', facts(fluxscale=False))
    make_split(tmp_path, 'AT2026yeh_spw3', None)
    return tmp_path


def test_check_writes_one_summary_line_per_split(obs, capsys):
    calibration_check.check(str(obs))

    summary = (obs / calibration_check.SUMMARY).read_text()
    rows = [line.split()[:2] for line in summary.splitlines() if not line.startswith('#')]
    assert rows == [['AT2026yeh_spw0', 'OK'], ['AT2026yeh_spw1', 'SUSPECT'],
                    ['AT2026yeh_spw2', 'FAILED'], ['AT2026yeh_spw3', 'FAILED']]
    # The same table is printed, so it shows at the end of 1GC_.sh.
    assert capsys.readouterr().out.strip() == summary.strip()


def ms(obs, name):
    return str(obs / name / (name + '.ms'))


def test_deep_image_uses_only_ok_splits(obs):
    calibration_check.check(str(obs))
    wanted = [ms(obs, 'AT2026yeh_spw' + str(i)) for i in range(4)]
    assert calibration_check.deep_image_ms(str(obs), wanted) == [wanted[0]]


def test_status_edited_by_hand_is_respected(obs):
    # The user looks at the SUSPECT spw1 and decides it is fine.
    calibration_check.check(str(obs))
    summary = obs / calibration_check.SUMMARY
    summary.write_text(summary.read_text().replace('AT2026yeh_spw1  SUSPECT', 'AT2026yeh_spw1  OK     '))
    wanted = [ms(obs, 'AT2026yeh_spw' + str(i)) for i in range(4)]
    assert calibration_check.deep_image_ms(str(obs), wanted) == wanted[:2]


def test_deep_image_runs_the_check_if_it_has_not_run(obs):
    # e.g. after calibrating with casa -c 1GC_.py instead of 1GC_.sh.
    wanted = [ms(obs, 'AT2026yeh_spw' + str(i)) for i in range(4)]
    assert calibration_check.deep_image_ms(str(obs), wanted) == [wanted[0]]
    assert (obs / calibration_check.SUMMARY).exists()


def fake_wsclean(tmp_path):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    record = tmp_path / 'wsclean_args.txt'
    wsclean = bin_dir / 'wsclean'
    wsclean.write_text('#!/bin/bash\necho "$@" >> ' + str(record) + '\n')
    wsclean.chmod(0o755)
    return bin_dir, record


def run_deep_script(obs, tmp_path, vislist):
    script = tmp_path / 'image_.sh'
    (obs / 'logs').mkdir(exist_ok=True)
    write_wsclean_scripts.write_imaging_header(str(script), str(obs / 'logs'))
    write_wsclean_scripts.write_deep_image(vislist, 2, str(script), 2048, 2.0, str(obs) + '/DEEP_IMAGE/',
                                           'AT2026yeh', python=sys.executable, obsdir=str(obs))
    bin_dir, record = fake_wsclean(tmp_path)
    env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ['PATH'])
    # Runs were started with . obs/image_.sh, so run it that way.
    result = subprocess.run(['bash', '-c', '. ' + str(script)], capture_output=True, text=True, env=env)
    return result, (record.read_text().split() if record.exists() else None)


def test_image_script_passes_only_ok_splits_to_wsclean(obs, tmp_path):
    vislist = [ms(obs, 'AT2026yeh_spw' + str(i)) for i in range(4)]
    result, args = run_deep_script(obs, tmp_path, vislist)
    assert result.returncode == 0, result.stderr
    assert args[-1] == vislist[0] and not set(vislist[1:]) & set(args)
    # Says what was left out and why.
    for name in ['AT2026yeh_spw1', 'AT2026yeh_spw2', 'AT2026yeh_spw3']:
        assert name in result.stdout + result.stderr


def test_image_script_makes_no_deep_image_if_no_split_is_ok(obs, tmp_path):
    vislist = [ms(obs, 'AT2026yeh_spw' + str(i)) for i in range(1, 4)]
    result, args = run_deep_script(obs, tmp_path, vislist)
    assert result.returncode == 0, result.stderr
    assert args is None
    assert 'no deep image' in (result.stdout + result.stderr).lower()


class FakeCasa:
    """Stand-ins for the CASA tasks a split's 1GC.py calls, to run the
    generated script in plain Python: fluxscale and flagdata's summary return
    values shaped like CASA 6.6's."""

    def __init__(self, tables_dir, fluxscale_return):
        self.tables_dir = tables_dir
        self.fluxscale_return = fluxscale_return

    def namespace(self):
        def task(name):
            def run(**kwargs):
                if 'caltable' in kwargs and name in ('gaincal', 'bandpass'):
                    os.makedirs(kwargs['caltable'], exist_ok=True)
                if name == 'fluxscale':
                    os.makedirs(kwargs['fluxtable'], exist_ok=True)
                    return self.fluxscale_return
                if name == 'flagdata' and kwargs.get('mode') == 'summary':
                    return {'flagged': 30.0, 'total': 120.0, 'antenna': {}}
                return None
            return run
        return {name: task(name) for name in
                ['flagdata', 'setjy', 'gaincal', 'bandpass', 'fluxscale', 'applycal', 'statwt']}


def test_calibration_script_saves_the_facts_the_check_needs(tmp_path):
    tables = str(tmp_path / 'CALIBRATION_TABLES') + '/'
    os.makedirs(tables)
    script = tmp_path / '1GC.py'
    fgc.first_generation_calibration('/obs/AT2026yeh_spw0.ms', 'AT2026yeh', ['3C286', '3C147'], '0038+416', '5',
                                     str(script), tables)

    exec(script.read_text(), FakeCasa(tables, fluxscale_result()).namespace())

    saved = json.loads(open(tables + calibration_check.FACTS).read())
    assert saved['target'] == 'AT2026yeh' and saved['gain_cal'] == '0038+416'
    assert saved['tables_missing'] == []
    assert saved['target_flags'] == {'flagged': 30.0, 'total': 120.0}
    assert calibration_check.rate(saved)[0] == 'OK'


def test_calibration_script_records_missing_tables_and_a_failed_fluxscale(tmp_path):
    tables = str(tmp_path / 'CALIBRATION_TABLES') + '/'
    os.makedirs(tables)
    script = tmp_path / '1GC.py'
    fgc.first_generation_calibration('/obs/AT2026yeh_spw0.ms', 'AT2026yeh', '3c286', '0038+416', '5',
                                     str(script), tables)
    casa = FakeCasa(tables, False).namespace()
    casa['fluxscale'] = lambda **kwargs: False  # fails and writes no table

    exec(script.read_text(), casa)

    saved = json.loads(open(tables + calibration_check.FACTS).read())
    assert saved['tables_missing'] == ['3c286.fluxscale']
    assert calibration_check.rate(saved)[0] == 'FAILED'


def test_parallel_calibration_ends_with_the_check(tmp_path):
    casa = tmp_path / 'fake_casa'
    casa.write_text('#!/bin/bash\nexit 0\n')
    casa.chmod(0o755)
    make_split(tmp_path, 'AT2026yeh_spw0', facts())
    make_split(tmp_path, 'AT2026yeh_spw1', facts(fluxscale=False))
    logdir = tmp_path / 'logs'
    logdir.mkdir()
    runner = tmp_path / '1GC_.sh'
    write_casa_scripts.write_parallel_calibration(
        [str(tmp_path / s / '1GC.py') for s in ['AT2026yeh_spw0', 'AT2026yeh_spw1']],
        str(casa), str(logdir), str(runner), 2, python=sys.executable, obsdir=str(tmp_path))

    result = subprocess.run(['bash', str(runner)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / calibration_check.SUMMARY).exists()
    assert 'AT2026yeh_spw1' in result.stdout and 'FAILED' in result.stdout
