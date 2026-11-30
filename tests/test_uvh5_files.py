import glob
import shutil
from pathlib import Path

import numpy as np
import pytest

from atari import uvh5_files

UVH5 = Path(__file__).parent / 'data' / 'uvh5'


def test_find_time_ids_lists_each_scan_once():
    # Each scan has 7 LoC tuning folders. Listing a scan once per file made
    # several workers convert it at the same time and crash.
    assert uvh5_files.find_time_ids(str(UVH5)) == [
        '61317_11988_5522216', '61317_13265_5561187', '61317_13928_5581420']


def test_find_fields_lists_each_field_once():
    assert uvh5_files.find_fields(str(UVH5)) == ['0038+416', '3c48', 'AT2026yeh']


def test_find_fields_leaves_out_skipped_fields(tmp_path):
    for name in ['uvh5_61325_18726_8491394_3C48_0001', 'uvh5_61325_19000_8500000_Stay_put_0001']:
        tuning = tmp_path / name / 'LoC.C0352'
        tuning.mkdir(parents=True)
        (tuning / (name + '.uvh5')).touch()
    assert uvh5_files.find_fields(str(tmp_path)) == ['3C48']


def test_converted_ms_are_listed_in_a_fixed_order(tmp_path, monkeypatch):
    # CASA concat numbers spectral windows in the order it receives the LOs
    # of each scan, so the order must not depend on how the filesystem lists
    # files. Make glob return them reversed, which a filesystem might do.
    names = ['uvh5_61317_11988_5522216_3c48_0001_Lo' + lo + '.ms' for lo in 'ABCD']
    for name in names:
        (tmp_path / name).mkdir()
    real_glob = glob.glob
    monkeypatch.setattr(glob, 'glob', lambda pattern: sorted(real_glob(pattern), reverse=True))

    found = uvh5_files.find_converted_ms(str(tmp_path))

    assert [Path(p).name for p in found] == names


def test_find_converted_ms_ignores_other_measurement_sets(tmp_path):
    # The final MS and CASA's temporary ones are made in the same folder, and
    # must never be passed to concat as if they were converted scans.
    names = ['uvh5_61317_11988_5522216_3c48_0001_Lo' + lo + '.ms' for lo in 'ABCD']
    for name in names + ['61317_AT2026yeh.ms', 'master_ms_tmp.ms', 'master_ms.ms']:
        (tmp_path / name).mkdir()

    found = uvh5_files.find_converted_ms(str(tmp_path))

    assert [Path(p).name for p in found] == names


def make_scans(folder, scans):
    for scan in scans:
        tuning = folder / scan / 'LoC.C0352'
        tuning.mkdir(parents=True)
        (tuning / (scan + '.uvh5')).touch()


def test_final_ms_name_is_mjd_and_target():
    assert uvh5_files.final_ms_name(str(UVH5)) == '61317_AT2026yeh.ms'


def test_final_ms_name_joins_targets_and_uses_the_first_scans_mjd(tmp_path):
    # Targets in alphabetical order; the MJD of the first scan, so an
    # observation that runs past midnight UTC keeps its start date. Skipped
    # scans count for neither.
    make_scans(tmp_path, ['uvh5_61324_80000_1000000_Stay_put_0001',
                          'uvh5_61325_80000_2000000_3C48_0001',
                          'uvh5_61325_81000_3000000_SN2026abc_0001',
                          'uvh5_61326_00100_4000000_AT2026yeh_0001'])

    assert uvh5_files.final_ms_name(str(tmp_path)) == '61325_AT2026yeh_SN2026abc.ms'


def test_final_ms_name_counts_extra_calibrators_as_calibrators(tmp_path):
    make_scans(tmp_path, ['uvh5_61325_80000_2000000_3C48_0001',
                          'uvh5_61325_81000_3000000_J1234+5678_0001',
                          'uvh5_61325_82000_4000000_AT2026yeh_0001'])
    extra = tmp_path / 'extra.dat'
    extra.write_text('J1234+5678\n')

    assert uvh5_files.final_ms_name(str(tmp_path), str(extra)) == '61325_AT2026yeh.ms'


def test_find_time_ids_skips_stay_put_scans(tmp_path):
    # Issue #5: Stay_put scans are recorded while the sources are below the
    # horizon, so they are not converted at all. The field name can contain
    # underscores, so it is everything between the time ID and the _0001.
    for scan in ['uvh5_61317_11988_5522216_3c48_0001',
                 'uvh5_61317_53798_6798156_Stay_put_0001']:
        tuning = tmp_path / scan / 'LoC.C0352'
        tuning.mkdir(parents=True)
        (tuning / (scan + '.uvh5')).touch()

    assert uvh5_files.find_time_ids(str(tmp_path)) == ['61317_11988_5522216']


def test_tuning_files_are_listed_in_a_fixed_order(tmp_path, monkeypatch):
    # Issue #12: the tunings of one LO are passed to pyuvdata together, so
    # list them in a fixed order rather than the filesystem's.
    folder = tmp_path / 'uvh5_61317_11988_5522216_3c48_0001'
    names = []
    for tuning in ['LoA.C0352', 'LoA.C0544', 'LoA.C0736']:
        (folder / tuning).mkdir(parents=True)
        (folder / tuning / (folder.name + '.uvh5')).touch()
        names.append(tuning)
    (folder / 'LoB.C0352').mkdir()
    (folder / 'LoB.C0352' / (folder.name + '.uvh5')).touch()
    real_glob = glob.glob
    monkeypatch.setattr(glob, 'glob', lambda pattern: sorted(real_glob(pattern), reverse=True))

    found = uvh5_files.find_tuning_files(str(folder) + '/', 'LoA')

    assert [Path(p).parent.name for p in found] == names


TUNINGS = ['C0352', 'C0544', 'C0736', 'C0928', 'C1120', 'C1312', 'C1504']
SCAN = 'uvh5_61317_13928_5581420_AT2026yeh_0001'


def test_every_lo_has_the_same_seven_tunings():
    # Each LO is 672 MHz recorded as 7 tunings of 96 MHz (192 channels of
    # 0.5 MHz), named by their first channel, so the names step by 192.
    assert uvh5_files.TUNINGS == TUNINGS
    assert [int(t[1:]) for t in TUNINGS] == list(range(352, 1505, 192))


def tuning_flags(uvd, tunings, channels_per_tuning=32):
    """For each tuning in frequency order, whether all its data is flagged."""
    flags = uvd.flag_array.all(axis=(0, 2))
    return [bool(flags[i * channels_per_tuning:(i + 1) * channels_per_tuning].all())
            for i in range(len(tunings))]


def test_tunings_missing_from_the_whole_observation_are_filled_with_flags():
    # Issue #10: LoD lacks C0544 and C0736 in every scan, so it had fewer
    # channels than the other LOs and CASA concat crashed.
    lod = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoD')
    loa = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoA')

    assert lod.Nfreqs == loa.Nfreqs == 7 * 32
    # The filled tunings sit where LoD's C0544 and C0736 would be: the same
    # offsets from C0352 as in LoA.
    assert np.allclose(lod.freq_array - lod.freq_array[0], loa.freq_array - loa.freq_array[0])
    assert tuning_flags(lod, TUNINGS) == [False, True, True, False, False, False, False]
    assert np.all(lod.data_array[:, 32:96] == 0)
    assert np.all(lod.nsample_array[:, 32:96] == 0)


def test_integrations_with_negative_nsample_are_flagged_and_reported(caplog):
    # Issue #20: the recorder writes nsample ~ -1.2e12 for the first
    # integration of a track (3c48's here, in every tuning and LO). pyuvdata
    # turned that into a negative WEIGHT and a NaN SIGMA, and the integration
    # was lost later without a word. Flag it when reading, and say so.
    import logging
    from pyuvdata import UVData
    scan = UVH5 / 'uvh5_61317_11988_5522216_3c48_0001'
    files = uvh5_files.find_tuning_files(str(scan) + '/', 'LoA')
    raw = UVData()
    raw.read(files, fix_old_proj=False)
    bad = (raw.nsample_array < 0).any(axis=(1, 2))
    first = raw.time_array == raw.time_array.min()
    assert np.array_equal(bad, first)  # the test data has the problem

    caplog.set_level(logging.INFO, logger='atari')
    loa = uvh5_files.read_lo(str(scan) + '/', 'LoA')

    assert loa.flag_array[first].all()
    assert np.all(loa.nsample_array[first] == 0)
    assert (loa.nsample_array >= 0).all()
    # Every other integration is untouched.
    assert np.array_equal(loa.flag_array[~first], raw.flag_array[~first])
    assert np.array_equal(loa.nsample_array[~first], raw.nsample_array[~first])
    assert np.array_equal(loa.data_array, raw.data_array)
    assert 'uvh5_61317_11988_5522216_3c48_0001 LoA' in caplog.text
    assert '1 of 3 integrations' in caplog.text


def test_a_negative_nsample_anywhere_flags_the_whole_integration():
    # Be conservative: if the recorder wrote a bad count for any baseline,
    # channel or polarisation, don't trust anything from that integration.
    from pyuvdata import UVData
    uvd = UVData()
    uvd.read(uvh5_files.find_tuning_files(str(UVH5 / SCAN) + '/', 'LoA'), fix_old_proj=False)
    times = np.unique(uvd.time_array)
    second = uvd.time_array == times[1]
    row = np.flatnonzero(second)[0]
    uvd.nsample_array[row, 5:10, 0] = -1
    before = uvd.copy()

    uvh5_files.flag_negative_nsample(uvd, 'test')

    assert uvd.flag_array[second].all()
    assert np.all(uvd.nsample_array[second] == 0)
    assert np.array_equal(uvd.flag_array[~second], before.flag_array[~second])
    assert np.array_equal(uvd.nsample_array[~second], before.nsample_array[~second])


def test_scans_without_negative_nsample_are_left_alone(caplog):
    import logging
    caplog.set_level(logging.INFO, logger='atari')
    loa = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoA')
    assert (loa.nsample_array > 0).all()
    assert 'nsample' not in caplog.text


def test_tuning_dropped_partway_through_is_filled_with_flags(tmp_path):
    # Issue #11: a recording node dropping out partway through leaves one
    # scan without a tuning the others have. CASA then made a new spectral
    # window for that scan. Filling it keeps the layout identical.
    data = tmp_path / 'uvh5'
    shutil.copytree(UVH5, data)
    shutil.rmtree(data / SCAN / 'LoA.C0736')

    dropped = uvh5_files.read_lo(str(data / SCAN) + '/', 'LoA')
    complete = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoA')

    assert np.allclose(dropped.freq_array, complete.freq_array)
    assert np.allclose(dropped.channel_width, complete.channel_width)
    assert tuning_flags(dropped, TUNINGS) == [False, False, True, False, False, False, False]
    # The data of the tunings that were recorded is unchanged.
    kept = np.r_[0:64, 96:224]
    assert np.array_equal(dropped.data_array[:, kept], complete.data_array[:, kept])


def test_lo_that_was_not_recorded_is_skipped(tmp_path):
    data = tmp_path / 'uvh5'
    shutil.copytree(UVH5, data)
    for tuning in (data / SCAN).glob('LoB.*'):
        shutil.rmtree(tuning)

    assert uvh5_files.read_lo(str(data / SCAN) + '/', 'LoB') is None


@pytest.mark.parametrize('dropped', [
    ['C0352'],                                       # start
    ['C1504'],                                       # end
    ['C0928'],                                       # middle
    ['C0352', 'C1504'],                              # start and end
    ['C0352', 'C0544', 'C1312', 'C1504'],            # both ends, two deep
    ['C0544', 'C0928', 'C1312'],                     # scattered
    ['C0352', 'C0736', 'C1120', 'C1504'],            # alternating, from the start
    ['C0352', 'C0544', 'C0736', 'C0928', 'C1120', 'C1312'],  # all but the last
    ['C0544', 'C0736', 'C0928', 'C1120', 'C1312', 'C1504'],  # all but the first
])
def test_missing_tunings_are_filled_at_their_true_frequencies(tmp_path, dropped):
    # Delete tunings from a complete LO, fill them, and compare with the
    # complete LO: the filled tunings must have exactly the frequencies the
    # real ones had, wherever the gaps are.
    scan = tmp_path / SCAN
    shutil.copytree(UVH5 / SCAN, scan)
    for tuning in dropped:
        shutil.rmtree(scan / ('LoA.' + tuning))

    filled = uvh5_files.read_lo(str(scan) + '/', 'LoA')
    complete = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoA')

    assert np.array_equal(filled.freq_array, complete.freq_array)
    assert np.array_equal(filled.channel_width, complete.channel_width)
    assert tuning_flags(filled, TUNINGS) == [t in dropped for t in TUNINGS]
    kept = np.concatenate([np.arange(i * 32, (i + 1) * 32)
                           for i, t in enumerate(TUNINGS) if t not in dropped])
    assert np.array_equal(filled.data_array[:, kept], complete.data_array[:, kept])
    assert np.array_equal(filled.flag_array[:, kept], complete.flag_array[:, kept])


def test_tuning_whose_name_does_not_match_its_frequencies_is_an_error(tmp_path):
    # Missing tunings are placed using the tuning names, so check the names
    # against the recorded frequencies rather than fill in the wrong place.
    # Swapping two tunings' names keeps every name valid.
    scan = tmp_path / SCAN
    shutil.copytree(UVH5 / SCAN, scan)
    shutil.rmtree(scan / 'LoA.C0736')
    (scan / 'LoA.C0544').rename(scan / 'LoA.swap')
    (scan / 'LoA.C0928').rename(scan / 'LoA.C0544')
    (scan / 'LoA.swap').rename(scan / 'LoA.C0928')

    with pytest.raises(ValueError, match='LoA.C0544'):
        uvh5_files.read_lo(str(scan) + '/', 'LoA')


def test_unknown_tuning_name_is_an_error(tmp_path):
    # A name outside the 7 expected tunings means a recording setup ATARI
    # doesn't know, so stop rather than guess where it belongs.
    scan = tmp_path / SCAN
    shutil.copytree(UVH5 / SCAN, scan)
    (scan / 'LoA.C1504').rename(scan / 'LoA.C1696')

    with pytest.raises(ValueError, match='C1696'):
        uvh5_files.read_lo(str(scan) + '/', 'LoA')


def test_tuning_missing_from_every_lo_is_filled(tmp_path):
    # Each LO is expected to have all 7 tunings on its own, regardless of
    # what the other LOs recorded, so a tuning no LO recorded is filled too.
    data = tmp_path / 'uvh5'
    shutil.copytree(UVH5, data)
    for tuning in data.glob('uvh5_*/Lo?.C0544'):
        shutil.rmtree(tuning)

    los = [uvh5_files.read_lo(str(data / SCAN) + '/', lo) for lo in ['LoA', 'LoB', 'LoC', 'LoD']]

    assert [uvd.Nfreqs for uvd in los] == [7 * 32] * 4
    complete = uvh5_files.read_lo(str(UVH5 / SCAN) + '/', 'LoA')
    assert np.array_equal(los[0].freq_array, complete.freq_array)
    for uvd in los:
        assert tuning_flags(uvd, TUNINGS)[1]


def test_converted_files_are_grouped_by_lo_in_time_order():
    # Setup combines, flags and averages each LO separately and in parallel
    # (issue #40), so the converted per-scan files are grouped by LO, each
    # group in time order (the time ID sorts by time).
    paths = ['/d/uvh5_61317_13265_5561187_0038+416_0001_LoB.ms',
             '/d/uvh5_61317_11988_5522216_3c48_0001_LoA.ms',
             '/d/uvh5_61317_11988_5522216_3c48_0001_LoB.ms',
             '/d/uvh5_61317_13265_5561187_0038+416_0001_LoA.ms',
             '/d/uvh5_61317_13928_5581420_AT2026yeh_0001_LoA.ms']
    groups = uvh5_files.group_by_lo(paths)
    assert list(groups) == ['LoA', 'LoB']
    assert groups['LoA'] == ['/d/uvh5_61317_11988_5522216_3c48_0001_LoA.ms',
                             '/d/uvh5_61317_13265_5561187_0038+416_0001_LoA.ms',
                             '/d/uvh5_61317_13928_5581420_AT2026yeh_0001_LoA.ms']
    assert groups['LoB'] == ['/d/uvh5_61317_11988_5522216_3c48_0001_LoB.ms',
                             '/d/uvh5_61317_13265_5561187_0038+416_0001_LoB.ms']


@pytest.mark.parametrize('sizes, available, expected', [
    ([40e9] * 4, 185e9, 4),    # 2026-09-18 p060: aoflagger needs ~0.8 x 40 GB each; all 4 fit (as tested)
    ([60e9] * 4, 185e9, 2),    # a longer observation: only 2 at a time
    ([5e9] * 4, 185e9, 4),     # small LOs: all at once
    ([300e9] * 4, 185e9, 1),   # too big for memory: one at a time (aoflagger reads from disk)
    ([40e9] * 2, 185e9, 2),    # fewer LOs than would fit
])
def test_flagging_jobs_fit_in_memory(sizes, available, expected):
    # aoflagger reads a whole LO into memory when it fits (needing ~0.8 x the
    # MS size: 31.8 GB for a 40 GB LO on 2026-09-18), and each process checks
    # free memory only for itself when it starts, so ATARI limits how many run
    # at once. Threads are not fixed: a job left running alone uses every core.
    assert uvh5_files.flagging_jobs(sizes, available) == expected


def test_prepare_iers_loads_the_table_in_this_process(monkeypatch):
    # Issue #46: the conversion workers inherit astropy's IERS table from the
    # main process. If it is loaded (and checked for age, which converting a
    # time does) only in the workers, a stale cached table makes every worker
    # download a new one at once, and the downloads collide.
    from astropy.utils import iers
    monkeypatch.setattr(iers.IERS_Auto, 'iers_table', None)
    assert uvh5_files.prepare_iers() is True
    assert iers.IERS_Auto.iers_table is not None


def test_prepare_iers_warns_instead_of_stopping(monkeypatch, caplog):
    # Offline, the update fails; older observations still convert with the
    # cached table, so warn rather than stop.
    from astropy.utils import iers

    def offline(*args, **kwargs):
        raise ValueError('no network')
    monkeypatch.setattr(iers.IERS_Auto, 'open', offline)
    assert uvh5_files.prepare_iers() is False
    assert 'IERS' in caplog.text and 'no network' in caplog.text
