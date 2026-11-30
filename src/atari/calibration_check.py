"""Rate each split's calibration after 1GC (issue #52).

A spw can fail calibration while every CASA task "succeeds" (CASA logs the
error and carries on), and CASA's SEVERE messages also appear in good splits,
so neither CASA's exit status nor its log tells good from bad. Instead each
split's 1GC.py saves a few facts (write_casa_scripts.write_calibration_facts),
and this rates them:

  FAILED   clearly unusable: calibration didn't finish, a calibration table is
           missing, fluxscale found no flux density for the gain calibrator, or
           (almost) all of the target is flagged after calibration.
  SUSPECT  probably bad, for a person to judge: the gain calibrator's
           fluxscale SNR is low, or its flux density is implausible.
  OK       everything else.

Every split is still imaged, but only OK splits go into the deep image. The
ratings are written to <obs>/calibration_summary.txt; change a status there by
hand (e.g. SUSPECT to OK) and run image_.sh again to override.

Run as  python -m atari.calibration_check <obs>  (1GC_.sh does this at the end).
"""
import argparse
import glob
import json
import os
import sys

FACTS = 'calibration_facts.json'      # in each split's CALIBRATION_TABLES/
SUMMARY = 'calibration_summary.txt'   # in the obs folder

# Thresholds, from the 68 splits of the 2026-09 to 11 runs (p060, p082).
# The gain calibrator's fluxscale SNR: every split known to have failed had
# SNR < 9; every good one >= 15, except 2026-09-23 p060 at 1.5 GHz (SNR 4.7,
# from RFI scatter between antennas, but correctly calibrated), which is why a
# low SNR makes a split SUSPECT rather than FAILED.
MIN_SNR = 10
# The gain calibrator's flux density (Jy). ATA gain calibrators are ~0.1-5 Jy;
# a failed split (p082 2026-10-14 spw3) gave 404 Jy.
FLUX_RANGE = (0.05, 10)
# The target's flagged fraction after calibration: six failed splits were
# 100% flagged; the most flagged good one 98.2% (heavy RFI at 1.5 GHz).
MAX_FLAGGED = 0.995


def gain_flux(fluxscale, gain_cal):
    """The gain calibrator's (flux density, error) from fluxscale's return
    value, or None. fluxscale returns False when it fails; spws without
    solutions have flux -1."""
    if not isinstance(fluxscale, dict):
        return None
    for field in fluxscale.values():
        if isinstance(field, dict) and field.get('fieldName') == gain_cal:
            for spw, value in field.items():
                if spw.isdigit() and value['fluxd'][0] > 0:
                    return value['fluxd'][0], value['fluxdErr'][0]
    return None


def rate(facts):
    """(status, reason, gain-calibrator flux (Jy), its SNR, target flagged
    fraction) for one split's saved facts (None if the split has none)."""
    if facts is None:
        return 'FAILED', 'calibration did not finish (no ' + FACTS + ')', None, None, None
    flux = snr = flagged = None
    measured = gain_flux(facts.get('fluxscale'), facts['gain_cal'])
    if measured:
        flux, err = measured
        snr = flux / err if err > 0 else float('inf')
    flags = facts.get('target_flags')
    if isinstance(flags, dict) and flags.get('total'):
        flagged = flags['flagged'] / flags['total']

    if facts.get('tables_missing'):
        reason = 'no ' + ', '.join(facts['tables_missing']) + ' table'
        return 'FAILED', reason, flux, snr, flagged
    if measured is None:
        return 'FAILED', 'fluxscale gave no flux density for ' + facts['gain_cal'], flux, snr, flagged
    if flagged is None:
        return 'FAILED', 'could not count the flags of ' + facts['target'], flux, snr, flagged
    if flagged >= MAX_FLAGGED:
        return ('FAILED', format(100 * flagged, '.1f') + '% of ' + facts['target'] + ' flagged after calibration',
                flux, snr, flagged)
    doubts = []
    if snr < MIN_SNR:
        doubts.append(facts['gain_cal'] + ' fluxscale SNR ' + format(snr, '.1f') + ' < ' + str(MIN_SNR))
    if not FLUX_RANGE[0] < flux < FLUX_RANGE[1]:
        doubts.append(facts['gain_cal'] + ' is ' + format(round(flux, 3), 'g') + ' Jy (expected '
                      + str(FLUX_RANGE[0]) + '-' + str(FLUX_RANGE[1]) + ')')
    if doubts:
        return 'SUSPECT', '; '.join(doubts), flux, snr, flagged
    return 'OK', '', flux, snr, flagged


def splits(obs):
    # The split folders: those with their own calibration script.
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(obs, '*', '1GC.py')))


def read_facts(obs, split):
    path = os.path.join(obs, split, 'CALIBRATION_TABLES', FACTS)
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def check(obs, out=None):
    """Rate every split in obs, write the summary and print it."""
    names = splits(obs)
    width = max([len(n) for n in names] + [len('split')])
    lines = ['# Calibration check, written after calibration (1GC_.sh). Every split is imaged;',
             '# only OK splits go into the deep image. To override, change a status',
             '# (e.g. SUSPECT to OK) and run image_.sh again.',
             '# ' + 'split'.ljust(width - 2) + '  status   gain cal flux (Jy)    SNR  target flagged  reason']
    for name in names:
        status, reason, flux, snr, flagged = rate(read_facts(obs, name))
        lines.append(name.ljust(width) + '  ' + status.ljust(7)
                     + '  ' + (format(flux, '18.3f') if flux is not None else '-'.rjust(18))
                     + '  ' + (format(snr, '5.1f') if snr is not None else '-'.rjust(5))
                     + '  ' + (format(100 * flagged, '13.1f') + '%' if flagged is not None else '-'.rjust(14))
                     + ('  ' + reason if reason else ''))
    text = '\n'.join(lines) + '\n'
    with open(os.path.join(obs, SUMMARY), 'w') as f:
        f.write(text)
    print(text, end='', file=out or sys.stdout)
    return text


def read_summary(obs):
    # {split: (status, rest of the line)} from the summary, as possibly edited.
    statuses = {}
    with open(os.path.join(obs, SUMMARY)) as f:
        for line in f:
            parts = line.split(None, 2)
            if len(parts) >= 2 and not line.startswith('#'):
                statuses[parts[0]] = (parts[1].upper(), parts[2].strip() if len(parts) > 2 else '')
    return statuses


def deep_image_ms(obs, vislist, out=None):
    """The measurement sets of vislist whose split is rated OK, rating the
    splits first if that hasn't been done. Reports the ones left out."""
    out = out or sys.stderr
    if not os.path.exists(os.path.join(obs, SUMMARY)):
        check(obs, out=out)
    statuses = read_summary(obs)
    keep = []
    for ms in vislist:
        split = os.path.basename(os.path.dirname(ms))
        status, rest = statuses.get(split, ('not rated', ''))
        if status == 'OK':
            keep.append(ms)
        else:
            print('Deep image: leaving out ' + split + ' (' + status
                  + (': ' + rest.split('  ')[-1] if rest else '') + ')', file=out)
    return keep


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m atari.calibration_check', description=__doc__.split('\n')[0])
    parser.add_argument('obs', help='the obs folder that holds the splits')
    parser.add_argument('--deep', nargs='+', metavar='MS',
                        help='print those of these measurement sets that may go into the deep image')
    args = parser.parse_args(argv)
    obs = os.path.abspath(args.obs)
    if args.deep:
        print(' '.join(deep_image_ms(obs, args.deep)))
    else:
        check(obs)


if __name__ == '__main__':
    main()
