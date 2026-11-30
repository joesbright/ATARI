from casacore.tables import table
import numpy as np


def flag_zero_visibilities(myms):
    # Flag every sample whose DATA is exactly zero, keeping existing flags,
    # and return the fraction of samples newly flagged. Dead antennas, feeds
    # and LOs are recorded as zeros without being flagged; calibration and
    # imaging would otherwise treat them as measurements.
    return flag_zeros_and_find_antennas(myms)[0]


def flag_zeros_and_find_antennas(myms):
    # As flag_zero_visibilities, and also return the names of the antennas
    # that appear in the data and of those with any non-zero DATA (in any
    # channel, correlation or row), so that antennas that recorded nothing at
    # all can be left out (issue #38). Read in chunks of rows, since DATA for
    # a full observation is large.
    newly = total = 0
    with table(myms + '/ANTENNA', ack=False) as t:
        names = t.getcol('NAME')
    present = np.zeros(len(names), dtype=bool)
    with_data = np.zeros(len(names), dtype=bool)
    with table(myms, readonly=False, ack=False) as t:
        step = 50000
        for start in range(0, t.nrows(), step):
            data = t.getcol('DATA', startrow=start, nrow=step)
            flag = t.getcol('FLAG', startrow=start, nrow=step)
            zero = data == 0
            new = zero & ~flag
            newly += new.sum()
            total += flag.size
            if new.any():
                t.putcol('FLAG', flag | new, startrow=start, nrow=step)
            ant1 = t.getcol('ANTENNA1', startrow=start, nrow=step)
            ant2 = t.getcol('ANTENNA2', startrow=start, nrow=step)
            has_data = ~zero.all(axis=(1, 2))
            present[ant1] = present[ant2] = True
            with_data[ant1[has_data]] = with_data[ant2[has_data]] = True
    return (newly / total if total else 0.0,
            {names[i] for i in np.flatnonzero(present)},
            {names[i] for i in np.flatnonzero(with_data)})


def fix_scans(myms):
    with table(myms, readonly=False, ack=False) as t:
        default_field = t.getcol('FIELD_ID')
        default_scans = t.getcol('SCAN_NUMBER')
        scans = default_scans

        scan_count = 0
        for i in range(len(default_field)):
            if i == 0:
                scans[i] = scan_count
            elif default_field[i] != default_field[i-1]:
                scan_count = scan_count + 1
                scans[i] = scan_count
            else:
                scans[i] = scan_count
        t.putcol('SCAN_NUMBER', scans)

    return()

def fix_spw(myms):
    with table(myms + '/SOURCE', readonly=False, ack=False) as t:
        default_ids = t.getcol('SPECTRAL_WINDOW_ID')
        new_ids = np.zeros(len(default_ids))

        t.putcol('SPECTRAL_WINDOW_ID', new_ids)

    return()