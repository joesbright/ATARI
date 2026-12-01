"""Tests for the code that writes the CASA (1GC_.py) and WSClean (image_.sh)
scripts. These build commands by joining strings, so the main risks are
broken quoting and steps in the wrong order."""
import ast

import numpy as np
import pytest

from atari import fgc, write_casa_scripts, write_wsclean_scripts


def casa_calls(script):
    """Parse a generated CASA script and return its top-level calls as
    (task name, {argument: value}) pairs. Parsing fails if the quoting is
    broken, so a successful parse is itself part of the test."""
    calls = []
    for node in ast.parse(script.read_text()).body:
        # Only CASA task calls such as gaincal(...), not methods like
        # tb.close(); with or without keeping the result
        # (fluxscale_result = fluxscale(...)).
        if (isinstance(node, (ast.Expr, ast.Assign)) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)):
            kwargs = {kw.arg: literal_or_source(kw.value) for kw in node.value.keywords}
            calls.append((node.value.func.id, kwargs))
    return calls


def literal_or_source(node):
    """The argument's value if it is a constant, otherwise its source text
    (e.g. clipminmax=[0,myclipmax] refers to a variable in the script)."""
    try:
        return ast.literal_eval(node)
    except ValueError:
        return ast.unparse(node)


def test_first_generation_calibration_recipe(tmp_path):
    script = tmp_path / '1GC_.py'
    fgc.write_dependencies(str(script))
    fgc.first_generation_calibration('/obs/target_spw0.ms', 'target', '3c286',
                                     '1331+305', '5', str(script), '/obs/CALIBRATION_TABLES/')

    calls = casa_calls(script)
    assert [name for name, _ in calls] == [
        'flagdata',                          # above the elevation limit, first
        'flagdata', 'flagdata',              # tfcrop, rflag
        'setjy',
        'gaincal', 'gaincal', 'bandpass',    # G0, K0, B0
        'gaincal', 'gaincal',                # G1 on flux cal, then phase cal
        'fluxscale',
        'applycal', 'applycal', 'applycal',  # flux cal, phase cal, target
        'flagdata', 'flagdata',
        'statwt',                            # weights from the final calibrated data
        'flagdata',                          # last: summary of the target's flags, for the check (#52)
    ]

    for name, kwargs in calls:
        assert kwargs['vis'] == '/obs/target_spw0.ms'
        if name in ('gaincal', 'bandpass'):
            assert kwargs['refant'] == '5'
            assert kwargs['caltable'].startswith('/obs/CALIBRATION_TABLES/')

    applied = [kwargs['field'] for name, kwargs in calls if name == 'applycal']
    assert applied == ['3c286', '1331+305', 'target']

    # Each target visibility is weighted by the measured scatter of the
    # calibrated data, so noisy antennas count for less instead of equally
    # (2026-09-18 p060: image noise 8-36% lower, fluxes unchanged to 0.1%).
    # Target only: a bright calibrator's real signal would inflate the scatter.
    name, kwargs = calls[-2]
    assert name == 'statwt'
    assert kwargs == {'vis': '/obs/target_spw0.ms', 'datacolumn': 'corrected', 'field': 'target'}
    # After it, only a summary of the target's flags (which changes nothing),
    # for the calibration check (issue #52).
    assert calls[-1] == ('flagdata', {'vis': '/obs/target_spw0.ms', 'mode': 'summary', 'field': 'target'})

    # The first flagging runs before calibration, so on DATA (CASA's default);
    # the final flagging must look at the calibrated data, where antenna gain
    # and bandpass differences no longer hide outliers (2026-09-18 p060: image
    # noise 1.8-2.9x lower). It covers all fields, calibrators included.
    flags = [kwargs for name, kwargs in calls if name == 'flagdata' and kwargs.get('mode') != 'summary']
    assert [f['mode'] for f in flags] == ['elevation', 'tfcrop', 'rflag', 'tfcrop', 'rflag']
    assert [f.get('datacolumn') for f in flags] == [None, None, None, 'corrected', 'corrected']
    assert all('field' not in f for f in flags)

    # Data above 87 degrees elevation, the ATA antennas' limit, are flagged
    # before anything else, in every field (issue #48): on 2026-11-06 p060 the
    # source was lost in a scan at 88-89 degrees, and its bad gains spoiled the
    # target scans either side through the interpolation in time. CASA
    # computes each antenna's elevation itself.
    assert flags[0] == {'vis': '/obs/target_spw0.ms', 'mode': 'elevation', 'upperlimit': 87}

    # One bandpass solution per flux-calibrator scan (CASA's bandpass defaults
    # to combine='scan', which averages all scans into one), interpolated
    # linearly in time when applied (issue #30).
    bandpass = [kwargs for name, kwargs in calls if name == 'bandpass']
    assert len(bandpass) == 1 and bandpass[0]['combine'] == ''
    # Normalised, so B0 carries only the shape and G1 all the amplitude:
    # fluxscale only rescales G1, so with bandpasses interpolated in time
    # between different flux calibrators (issue #44) an unnormalised B0 would
    # carry each calibrator's model scale past fluxscale's control.
    assert bandpass[0]['solnorm'] is True
    b_table = bandpass[0]['caltable']
    for name, kwargs in calls:
        if name == 'applycal':
            assert kwargs['interp'][kwargs['gaintable'].index(b_table)] == 'linear', kwargs['field']


def test_image_all_fields_writes_one_wsclean_command_per_field(tmp_path):
    script = tmp_path / 'image_.sh'
    fgc.image_all_fields('/obs/target_spw0.ms', 2, 0, 1, 'target', '3c286', '1331+305',
                         str(script), 4096, 1.5, '/obs/IMAGES/')

    commands = wsclean_commands(script)
    assert len(commands) == 3
    for command, field, name in zip(commands, ['2', '0', '1'], ['target', '3c286', '1331+305']):
        assert command[0] == 'wsclean'
        assert command[command.index('-field') + 1] == field
        assert command[command.index('-name') + 1] == '/obs/IMAGES/' + name + '_automask'
        assert command[command.index('-size') + 1:command.index('-size') + 3] == ['4096', '4096']
        assert command[command.index('-weight') + 1:command.index('-weight') + 3] == ['briggs', '0.7']
        assert command[-1] == '/obs/target_spw0.ms'


def test_deep_image_combines_all_measurement_sets(tmp_path):
    script = tmp_path / 'image_.sh'
    fgc.deep_image(['/obs/a.ms', '/obs/b.ms'], 2, str(script), 4096, 1.5,
                   '/obs/DEEP_IMAGE/', 'target')

    command = wsclean_line(script)
    assert command[command.index('-weight') + 1:command.index('-weight') + 3] == ['briggs', '0.7']
    # The measurement sets are chosen when image_.sh runs, from those rated OK
    # by the calibration check (issue #52; tested in test_calibration_check.py).
    assert command[-1] == '$DEEP_MS'
    check = [line for line in script.read_text().splitlines() if line.startswith('DEEP_MS=')][0]
    assert check.endswith('--deep /obs/a.ms /obs/b.ms)')


def wsclean_commands(script):
    # The words of every WSClean command in a script, from 'wsclean' on
    # (image_.sh starts each line with its log and temporary folder).
    commands = []
    for line in script.read_text().splitlines():
        words = line.split()
        if 'wsclean' in words:
            commands.append(words[words.index('wsclean'):])
    return commands


def wsclean_line(script):
    # The words of the one WSClean command in a script.
    commands = wsclean_commands(script)
    assert len(commands) == 1
    return commands[0]


def test_deep_image_gives_each_option_once_with_the_per_field_cleaning(tmp_path):
    # Issue #54: the deep command passed -auto-threshold 5 and then 1; WSClean
    # keeps the last, so the 5 did nothing. Each option should appear once, and
    # the deep image should clean like the per-field images.
    deep, single = tmp_path / 'deep.sh', tmp_path / 'single.sh'
    fgc.deep_image(['/obs/a.ms', '/obs/b.ms'], 2, str(deep), 4096, 1.5,
                   '/obs/DEEP_IMAGE/', 'target')
    fgc.image_all_fields('/obs/a.ms', 2, 0, 1, 'target', '3c286', '1331+305',
                         str(single), 4096, 1.5, '/obs/IMAGES/')

    deep_command = wsclean_line(deep)
    single_command = wsclean_commands(single)[0]
    options = [word for word in deep_command if word.startswith('-')]
    assert len(options) == len(set(options)), options
    for option in ['-auto-mask', '-auto-threshold']:
        assert (deep_command[deep_command.index(option) + 1]
                == single_command[single_command.index(option) + 1])


def test_per_field_and_deep_images_use_the_same_weighting():
    # Chosen from a robust sweep on 2026-09-18 p060 (0.3-1.3 in steps of 0.1):
    # 0.7 was within 0-2.6% of the lowest noise at 3, 5 and 7 GHz; 0.5 was
    # 1.8-7.6% worse, and natural weighting was never best.
    assert write_wsclean_scripts.BRIGGS_ROBUST == 0.7


def test_flag_antennas_command_is_valid(tmp_path):
    # Issue #7: the path was written without quotes, so the command was not
    # valid Python and CASA never flagged anything.
    script = tmp_path / 'flag_command.py'
    write_casa_scripts.write_flag_antennas('/obs/master_ms.ms', '0,5', str(script))

    assert casa_calls(script) == [
        ('flagdata', {'vis': '/obs/master_ms.ms', 'mode': 'manual', 'antenna': '0,5'})]


@pytest.mark.parametrize('flagged, selection', [
    ([], ''),                                      # nothing flagged everywhere
    ([4, 5, 6, 7, 8, 9, 10, 11], '3:0~3;12~27'),   # LoD's filled C0544, C0736
    ([0, 1, 2, 3], '3:4~27'),                      # start
    ([24, 25, 26, 27], '3:0~23'),                  # end
    ([0, 1, 10, 27], '3:2~9;11~26'),               # several gaps
    (list(range(28)), ''),                         # everything: leave CASA to report it
])
def test_channel_selection_leaves_out_channels_flagged_everywhere(flagged, selection):
    # Issue #10 follow-up: fluxscale reports each spw's flux density at the
    # centre of the G1 solve's selected channels, flagged or not, so leave
    # out channels with no data at all (e.g. filled tunings).
    mask = np.zeros(28, dtype=bool)
    mask[flagged] = True
    assert write_casa_scripts.channel_selection(3, mask) == selection


def test_g1_solves_use_the_channel_selection(tmp_path):
    script = tmp_path / '1GC_.py'
    fgc.first_generation_calibration('/obs/target_spw3.ms', 'target', '3c286', '1331+305', '5',
                                     str(script), '/obs/CALIBRATION_TABLES/', g1_spw='3:0~3;12~27')

    gaincals = [kwargs for name, kwargs in casa_calls(script) if name == 'gaincal']
    for kwargs in gaincals:
        if kwargs['caltable'].endswith('.G1'):
            assert kwargs['spw'] == '3:0~3;12~27'
        else:
            assert 'spw' not in kwargs
    assert sum(k['caltable'].endswith('.G1') for k in gaincals) == 2


def test_parallel_calibration_runs_splits_together_and_reports_failures(tmp_path):
    # 1GC_.sh runs each split's calibration script in its own CASA process,
    # several at once (CASA's calibration uses ~1 core), and must not hide a
    # failure. A stand-in for CASA records each run, takes 1 s, and fails for
    # one split.
    import subprocess
    import time

    record = tmp_path / 'record.txt'
    casa = tmp_path / 'fake_casa'
    casa.write_text('#!/bin/bash\n'
                    'script="${@: -1}"\n'
                    'echo "start $script" >> ' + str(record) + '\n'
                    'echo "calibrating $script"\n'
                    'sleep 1\n'
                    'case "$script" in *broken*) exit 3;; esac\n')
    casa.chmod(0o755)
    scripts = []
    for name in ['target_spw0', 'target_spw1', 'broken_spw2']:
        (tmp_path / name).mkdir()
        scripts.append(str(tmp_path / name / '1GC.py'))
        (tmp_path / name / '1GC.py').write_text('# calibration\n')
    logdir = tmp_path / 'logs'
    logdir.mkdir()
    runner = tmp_path / '1GC_.sh'
    write_casa_scripts.write_parallel_calibration(scripts, str(casa), str(logdir), str(runner), 3)

    start = time.monotonic()
    result = subprocess.run(['bash', str(runner)], capture_output=True, text=True)
    elapsed = time.monotonic() - start

    assert sorted(record.read_text().split()[1::2]) == sorted(scripts)
    assert elapsed < 2.5, 'the three 1 s calibrations did not run in parallel'
    for name in ['target_spw0', 'target_spw1', 'broken_spw2']:
        assert 'calibrating' in (logdir / ('1GC_' + name + '.log')).read_text()
    assert result.returncode != 0
    failed = [line for line in result.stdout.splitlines() if line.startswith('FAILED')]
    assert len(failed) == 1 and 'broken_spw2' in failed[0]


@pytest.mark.parametrize('ids, selection', [
    ('5', '!5;!5&&&'),
    ('2,5', '!2,5;!2&&&;!5&&&'),
])
def test_antenna_deselection_removes_cross_and_autocorrelations(ids, selection):
    # In CASA 6.6, '!N' removes only antenna N's cross-correlations and
    # '!N&&&' only its autocorrelation, so both are needed (checked with
    # mstransform on the test data, 2026-11-30). Indices, not names: CASA
    # reads ATA names such as 1e as numbers.
    assert write_casa_scripts.deselect_antennas(ids) == selection

