import os
import sys

# Briggs robust weighting for every image. Chosen from a sweep on 2026-09-18
# p060 (28 antennas, after flagging the calibrated data and statwt; robust 0.3
# to 1.3 in steps of 0.1): 0.7 was within 0-2.6% of the lowest noise at 3, 5
# and 7 GHz, while 0.5 was 1.8-7.6% worse and natural weighting was never best.
# Worth re-checking when the array or its uv coverage changes.
BRIGGS_ROBUST = 0.7


# How many WSClean runs image_.sh runs at once (override with ATARI_IMAGE_JOBS).
# One WSClean run used 4.4 of comp-node9's 12 cores on average and never more
# than 8 (measured on 2026-09-18 p060, issue #41), so 3 fill the node.
IMAGE_JOBS = 3


def write_imaging_header(script_name, logdir, jobs=IMAGE_JOBS):
    # The start of image_.sh (issue #41): every split's images run `jobs` at
    # a time, each with its own log in logdir; write_deep_image adds the deep
    # image, after all of them, and the end. The whole script runs in a
    # subshell, so it can be run with bash or sourced (. image_.sh) without
    # leaving anything in the calling shell.
    lines = [
        '#!/bin/bash',
        '# Images every split\'s fields, $ATARI_IMAGE_JOBS at a time (default ' + str(jobs) + '), then the',
        '# deep image. One WSClean log per image: ' + os.path.join(logdir, 'wsclean_<image>.log'),
        '# Exits non-zero if an image failed.',
        '(',
        'JOBS=${ATARI_IMAGE_JOBS:-' + str(jobs) + '}',
        'FAILED_IMAGES=$(mktemp)',
        'run_image() {',
        '    # $1: log, $2: temporary folder for WSClean, then the WSClean command.',
        '    local log=$1 tmp=$2',
        '    shift 2',
        '    mkdir -p "$tmp"',
        '    if "$@" > "$log" 2>&1; then',
        '        echo "done    $(basename "$log" .log)"',
        '    else',
        '        echo "FAILED  $(basename "$log" .log) (log: $log)"',
        '        echo "$log" >> "$FAILED_IMAGES"',
        '    fi',
        '    rmdir "$tmp" 2>/dev/null',
        '}',
        'image() {',
        '    # Start an image in the background once fewer than $JOBS are running.',
        '    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done',
        '    run_image "$@" &',
        '}',
        'echo "Imaging, $JOBS at a time..."',
    ]
    with open(script_name, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def log_and_temp(logdir, image, temp_dir):
    # The arguments before a WSClean command in image_.sh: its log and its
    # own temporary folder, quoted for bash.
    return "'" + os.path.join(logdir, 'wsclean_' + image + '.log') + "' '" + temp_dir + "' "


def common_options():
    # Options of every WSClean command. -no-update-model-required: don't
    # write the clean model into the MS (MODEL_DATA). Several WSClean runs
    # image fields of the same split at once (issue #41), and nothing after
    # imaging uses the model; it also stops stale models confusing a later
    # recalibration (2026-11-20). Self-calibration would need it written as a
    # deliberate step.
    return '-no-update-model-required '


def write_wsclean(vis, 
                target,
                flux_cals,
                phase_cal,
                target_name,
                flux_cal_names,
                phase_cal_name,
                script_name,
                size,
                scale,
                outdir):
    
    # Each image's log goes in the obs folder's logs/ (outdir is
    # <obs>/<split>/IMAGES/), and its temporary files in its own folder in
    # IMAGES/, so images of the same split can run at once (issue #41).
    split = os.path.basename(os.path.normpath(os.path.dirname(os.path.normpath(outdir))))
    logdir = os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(outdir))), 'logs')
    f = open(script_name, 'a')
    f.write('#####' + str(vis) + '#####\n')

    # The target, every flux calibrator (field IDs and names, in the same
    # order; a single one may be given on its own) and the gain calibrator.
    if not isinstance(flux_cals, (list, tuple)):
        flux_cals, flux_cal_names = [flux_cals], [flux_cal_names]
    names = [target_name] + list(flux_cal_names) + [phase_cal_name]
    for i, field in enumerate([target] + list(flux_cals) + [phase_cal]):

        args = 'image ' + log_and_temp(logdir, split + '_' + str(names[i]), outdir + 'tmp_' + str(names[i]))
        args += 'wsclean '
        args += common_options()
        args += '-temp-dir ' + outdir + 'tmp_' + str(names[i]) + ' '
        args += '-niter 50000 '
        args += '-size ' + str(size) + ' ' + str(size) + ' '
        args += '-scale ' + str(scale) + 'asec '
        args += '-field ' + str(field) + ' '
        args += '-reorder '
        args += '-name ' + outdir + str(names[i]) + '_automask '
        args += '-data-column CORRECTED_DATA '
        args += '-join-channels '
        args += '-channels-out 4 '
        args += '-fit-spectral-pol 2 '
        args += '-weight briggs ' + str(BRIGGS_ROBUST) + ' '
        args += '-mgain 0.7 '
        args += '-local-rms '
        args += '-auto-mask 5 '
        args += '-auto-threshold 1 '
        args += '-multiscale '
        args += '-multiscale-scales 0,3,9 '
        args += vis

        f.write(args + '\n')
    f.close()
        
    return None

def write_deep_image(vislist,
               field,
               script_name,
               size,
               scale,
               outdir,
               target_name,
               python=None,
               obsdir=None):
    # The deep image combines the splits rated OK by the calibration check
    # (atari.calibration_check, issue #52), chosen when image_.sh runs, after
    # calibration: a split whose calibration failed would spoil it. python:
    # the Python that has ATARI installed (default: this one); obsdir: the
    # folder holding the splits (default: the one above the first split).
    python = python or sys.executable
    obsdir = obsdir or os.path.dirname(os.path.dirname(vislist[0]))

    logdir = os.path.join(obsdir, 'logs')
    f = open(script_name, 'a')
    # After every split's images (issue #41).
    f.write('wait\n')
    args = 'run_image ' + log_and_temp(logdir, 'deep_' + str(target_name), outdir + 'tmp')
    args += 'wsclean '
    args += common_options()
    args += '-temp-dir ' + outdir + 'tmp '
    args += '-niter 50000 '
    args += '-size ' + str(size) + ' ' + str(size) + ' '
    args += '-scale ' + str(scale) + 'asec '
    args += '-field ' + str(field) + ' '
    args += '-reorder '
    args += '-name ' + outdir + str(target_name) + '_automask '
    args += '-data-column CORRECTED_DATA '
    args += '-join-channels '
    args += '-channels-out 4 '
    args += '-fit-spectral-pol 2 '
    args += '-weight briggs ' + str(BRIGGS_ROBUST) + ' '
    args += '-mgain 0.7 '
    args += '-local-rms '
    args += '-auto-mask 5 '
    args += '-auto-threshold 1 '
    args += '-multiscale '
    args += '-multiscale-scales 0,3,9 '
    args += '$DEEP_MS'

    f.write('# Deep image of ' + str(target_name) + ': only the splits rated OK in '
            + os.path.join(obsdir, 'calibration_summary.txt') + '\n')
    f.write("DEEP_MS=$('" + python + "' -m atari.calibration_check '" + obsdir + "' --deep "
            + ' '.join(vislist) + ')\n')
    f.write('if [ -n "$DEEP_MS" ]; then\n')
    f.write(args + '\n')
    f.write('else\n')
    f.write('echo "No split of ' + str(target_name) + ' was rated OK by the calibration check, '
            'so there is no deep image."\n')
    f.write('fi\n')
    f.write('if [ -s "$FAILED_IMAGES" ]; then status=1; echo "Imaging failed for at least one image (see FAILED above)."; '
            'else status=0; echo "All images made."; fi\n')
    f.write('rm -f "$FAILED_IMAGES"\n')
    f.write('exit $status\n')
    f.write(')\n')
    f.close()

    return None
