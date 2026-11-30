#!/bin/bash
# Images every split's fields, $ATARI_IMAGE_JOBS at a time (default 3), then the
# deep image. One WSClean log per image: {WORKDIR}/logs/wsclean_<image>.log
# Exits non-zero if an image failed.
(
JOBS=${ATARI_IMAGE_JOBS:-3}
FAILED_IMAGES=$(mktemp)
run_image() {
    # $1: log, $2: temporary folder for WSClean, then the WSClean command.
    local log=$1 tmp=$2
    shift 2
    mkdir -p "$tmp"
    if "$@" > "$log" 2>&1; then
        echo "done    $(basename "$log" .log)"
    else
        echo "FAILED  $(basename "$log" .log) (log: $log)"
        echo "$log" >> "$FAILED_IMAGES"
    fi
    rmdir "$tmp" 2>/dev/null
}
image() {
    # Start an image in the background once fewer than $JOBS are running.
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
    run_image "$@" &
}
echo "Imaging, $JOBS at a time..."
#####{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms#####
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw0_AT2026yeh.log' '{WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_AT2026yeh' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_AT2026yeh -niter 50000 -size 2048 2048 -scale 9.522411109629305asec -field 2 -reorder -name {WORKDIR}/AT2026yeh_spw0/IMAGES/AT2026yeh_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw0_3c48.log' '{WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_3c48' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_3c48 -niter 50000 -size 2048 2048 -scale 9.522411109629305asec -field 0 -reorder -name {WORKDIR}/AT2026yeh_spw0/IMAGES/3c48_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw0_0038+416.log' '{WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_0038+416' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw0/IMAGES/tmp_0038+416 -niter 50000 -size 2048 2048 -scale 9.522411109629305asec -field 1 -reorder -name {WORKDIR}/AT2026yeh_spw0/IMAGES/0038+416_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms
#####{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms#####
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw1_AT2026yeh.log' '{WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_AT2026yeh' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_AT2026yeh -niter 50000 -size 2048 2048 -scale 5.475272562265205asec -field 2 -reorder -name {WORKDIR}/AT2026yeh_spw1/IMAGES/AT2026yeh_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw1_3c48.log' '{WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_3c48' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_3c48 -niter 50000 -size 2048 2048 -scale 5.475272562265205asec -field 0 -reorder -name {WORKDIR}/AT2026yeh_spw1/IMAGES/3c48_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw1_0038+416.log' '{WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_0038+416' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw1/IMAGES/tmp_0038+416 -niter 50000 -size 2048 2048 -scale 5.475272562265205asec -field 1 -reorder -name {WORKDIR}/AT2026yeh_spw1/IMAGES/0038+416_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms
#####{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms#####
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw2_AT2026yeh.log' '{WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_AT2026yeh' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_AT2026yeh -niter 50000 -size 2048 2048 -scale 3.84226430449681asec -field 2 -reorder -name {WORKDIR}/AT2026yeh_spw2/IMAGES/AT2026yeh_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw2_3c48.log' '{WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_3c48' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_3c48 -niter 50000 -size 2048 2048 -scale 3.84226430449681asec -field 0 -reorder -name {WORKDIR}/AT2026yeh_spw2/IMAGES/3c48_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw2_0038+416.log' '{WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_0038+416' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw2/IMAGES/tmp_0038+416 -niter 50000 -size 2048 2048 -scale 3.84226430449681asec -field 1 -reorder -name {WORKDIR}/AT2026yeh_spw2/IMAGES/0038+416_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms
#####{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms#####
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw3_AT2026yeh.log' '{WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_AT2026yeh' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_AT2026yeh -niter 50000 -size 2048 2048 -scale 2.9595685449133606asec -field 2 -reorder -name {WORKDIR}/AT2026yeh_spw3/IMAGES/AT2026yeh_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw3_3c48.log' '{WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_3c48' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_3c48 -niter 50000 -size 2048 2048 -scale 2.9595685449133606asec -field 0 -reorder -name {WORKDIR}/AT2026yeh_spw3/IMAGES/3c48_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms
image '{WORKDIR}/logs/wsclean_AT2026yeh_spw3_0038+416.log' '{WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_0038+416' wsclean -no-update-model-required -temp-dir {WORKDIR}/AT2026yeh_spw3/IMAGES/tmp_0038+416 -niter 50000 -size 2048 2048 -scale 2.9595685449133606asec -field 1 -reorder -name {WORKDIR}/AT2026yeh_spw3/IMAGES/0038+416_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 {WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms
wait
# Deep image of AT2026yeh: only the splits rated OK in {WORKDIR}/calibration_summary.txt
DEEP_MS=$('{PYTHON}' -m atari.calibration_check '{WORKDIR}' --deep {WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms {WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms {WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms {WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms)
if [ -n "$DEEP_MS" ]; then
run_image '{WORKDIR}/logs/wsclean_deep_AT2026yeh.log' '{WORKDIR}//DEEP_IMAGE/tmp' wsclean -no-update-model-required -temp-dir {WORKDIR}//DEEP_IMAGE/tmp -niter 50000 -size 2048 2048 -scale 2.9595685449133606asec -field 2 -reorder -name {WORKDIR}//DEEP_IMAGE/AT2026yeh_automask -data-column CORRECTED_DATA -join-channels -channels-out 4 -fit-spectral-pol 2 -weight briggs 0.7 -mgain 0.7 -local-rms -auto-mask 5 -auto-threshold 1 -multiscale -multiscale-scales 0,3,9 $DEEP_MS
else
echo "No split of AT2026yeh was rated OK by the calibration check, so there is no deep image."
fi
if [ -s "$FAILED_IMAGES" ]; then status=1; echo "Imaging failed for at least one image (see FAILED above)."; else status=0; echo "All images made."; fi
rm -f "$FAILED_IMAGES"
exit $status
)
