"""Tests for image_.sh running WSClean in parallel (issue #41): each split's
images several at a time, each with its own log and temporary folder and
without writing the clean model into the MS, then the deep image last."""
import os
import shlex
import subprocess
import time

from atari import fgc, write_wsclean_scripts
from test_calibration_check import facts, make_split


def fake_wsclean(tmp_path, fail_name=None, seconds=1):
    # Records "start <name> <time>" and "end <name> <time>", takes `seconds`,
    # and fails for the image whose -name contains fail_name.
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    record = tmp_path / 'record.txt'
    wsclean = bin_dir / 'wsclean'
    wsclean.write_text(
        '#!/bin/bash\n'
        'name=$(echo "$@" | sed "s/.*-name \\([^ ]*\\).*/\\1/")\n'
        'echo "start $name $(date +%s.%N)" >> ' + str(record) + '\n'
        'echo "wsclean output for $name"\n'
        'sleep ' + str(seconds) + '\n'
        'echo "end $name $(date +%s.%N)" >> ' + str(record) + '\n'
        + ('case "$name" in *' + fail_name + '*) exit 2;; esac\n' if fail_name else ''))
    wsclean.chmod(0o755)
    return bin_dir, record


def write_image_script(obs, splits, jobs_default=3):
    # image_.sh for these splits (each with target, one flux and one gain
    # calibrator) and the deep image, as atari-setup writes it.
    script = obs / 'image_.sh'
    (obs / 'logs').mkdir(exist_ok=True)
    write_wsclean_scripts.write_imaging_header(str(script), str(obs / 'logs'), jobs_default)
    vislist = []
    for name in splits:
        ms = make_split(obs, name, facts())
        (obs / name / 'IMAGES').mkdir()
        vislist.append(ms)
        fgc.image_all_fields(ms, 2, 0, 1, 'AT2026yeh', '3c286', '0038+416', str(script), 512, 2.0,
                             str(obs / name / 'IMAGES') + '/')
    (obs / 'DEEP_IMAGE').mkdir()
    fgc.deep_image(vislist, 2, str(script), 512, 2.0, str(obs / 'DEEP_IMAGE') + '/', 'AT2026yeh')
    return script


def run(script, bin_dir, how='bash', jobs=None):
    env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ['PATH'])
    if jobs:
        env['ATARI_IMAGE_JOBS'] = str(jobs)
    # image_.sh is run with bash, or sourced as before (. obs/image_.sh).
    command = ['bash', str(script)] if how == 'bash' else ['bash', '-c', '. ' + shlex.quote(str(script))]
    return subprocess.run(command, capture_output=True, text=True, env=env)


def most_at_once(times):
    events = sorted([(t['start'], 1) for t in times.values()] + [(t['end'], -1) for t in times.values()])
    now = most = 0
    for _, step in events:
        now += step
        most = max(most, now)
    return most


def test_images_run_three_at_a_time_and_the_deep_image_last(tmp_path):
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0', 'AT2026yeh_spw1'])
    bin_dir, record = fake_wsclean(tmp_path)

    start = time.monotonic()
    result = run(script, bin_dir)
    elapsed = time.monotonic() - start

    assert result.returncode == 0, result.stdout + result.stderr
    times = intervals_by_line(record)
    assert len(times) == 7  # 3 fields x 2 splits, and the deep image
    assert most_at_once(times) == 3
    assert elapsed < 5, 'six 1 s images, three at a time, then the deep image, took ' + str(elapsed)
    deep = [t for name, t in times.items() if '/DEEP_IMAGE/' in name][0]
    assert deep['start'] >= max(t['end'] for name, t in times.items() if '/DEEP_IMAGE/' not in name)
    assert 'All images made' in result.stdout


def intervals_by_line(record):
    # {full image name: {'start': t, 'end': t}}, keeping the folder so the two
    # splits' images of the same field are told apart.
    times = {}
    for line in record.read_text().splitlines():
        what, name, t = line.split()
        times.setdefault(name, {})[what] = float(t)
    return times


def test_number_at_once_can_be_changed(tmp_path):
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0', 'AT2026yeh_spw1'])
    bin_dir, record = fake_wsclean(tmp_path)
    assert run(script, bin_dir, jobs=1).returncode == 0
    assert most_at_once(intervals_by_line(record)) == 1


def test_each_image_has_its_own_log(tmp_path):
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0'])
    bin_dir, record = fake_wsclean(tmp_path, seconds=0)
    result = run(script, bin_dir)
    assert result.returncode == 0
    logs = sorted(p.name for p in (obs / 'logs').glob('wsclean_*.log'))
    assert logs == ['wsclean_AT2026yeh_spw0_0038+416.log', 'wsclean_AT2026yeh_spw0_3c286.log',
                    'wsclean_AT2026yeh_spw0_AT2026yeh.log', 'wsclean_deep_AT2026yeh.log']
    assert 'wsclean output for' in (obs / 'logs' / 'wsclean_AT2026yeh_spw0_3c286.log').read_text()
    # WSClean's output goes to the logs, not the terminal.
    assert 'wsclean output for' not in result.stdout


def test_a_failed_image_is_reported_and_the_rest_still_run(tmp_path):
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0', 'AT2026yeh_spw1'])
    bin_dir, record = fake_wsclean(tmp_path, fail_name='spw1/IMAGES/3c286', seconds=0)
    result = run(script, bin_dir)
    assert result.returncode != 0
    failed = [line for line in result.stdout.splitlines() if line.startswith('FAILED')]
    assert len(failed) == 1 and 'AT2026yeh_spw1_3c286' in failed[0]
    assert len([l for l in record.read_text().splitlines() if l.startswith('end')]) == 7


def test_sourcing_the_script_still_works(tmp_path):
    # Runs were started with ". obs/image_.sh"; that must keep working and
    # leave nothing behind in the calling shell.
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0'])
    bin_dir, record = fake_wsclean(tmp_path, seconds=0)
    env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ['PATH'])
    result = subprocess.run(['bash', '-c', '. ' + shlex.quote(str(script)) + '; echo "status $?";'
                             ' type run_image >/dev/null 2>&1 && echo leaked || echo clean'],
                            capture_output=True, text=True, env=env)
    assert 'status 0' in result.stdout and 'clean' in result.stdout, result.stdout + result.stderr
    assert len([l for l in record.read_text().splitlines() if l.startswith('end')]) == 4


def wsclean_commands(script):
    # The words of every WSClean command in a script.
    commands = []
    for line in script.read_text().splitlines():
        words = shlex.split(line) if 'wsclean ' in line else []
        if 'wsclean' in words:
            commands.append(words[words.index('wsclean'):])
    return commands


def test_every_image_leaves_the_ms_alone_and_has_its_own_temporary_folder(tmp_path):
    # Several WSClean processes read the same split at once: none may write
    # its clean model into the MS (MODEL_DATA), and with -reorder each needs
    # its own folder for its temporary files, which are named after the MS.
    obs = tmp_path / 'obs'
    obs.mkdir()
    script = write_image_script(obs, ['AT2026yeh_spw0', 'AT2026yeh_spw1'])
    commands = wsclean_commands(script)
    assert len(commands) == 7
    temp_dirs = []
    for command in commands:
        assert '-no-update-model-required' in command
        temp_dirs.append(command[command.index('-temp-dir') + 1])
    assert len(set(temp_dirs)) == len(temp_dirs)
