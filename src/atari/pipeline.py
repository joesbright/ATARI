import os
import shutil
import sys
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from casacore.tables import table
import casacore.tables
from atari import fgc as FGC
import scipy as sp
import math
from atari import fix_scans
from atari.write_wsclean_scripts import IMAGE_JOBS, write_imaging_header
from atari.calibrators import calibrator_problems, classify_field
from atari.cli import input_kind, output_folder, parse_args, resolve_refant
from atari.log import Progress, logger, run, run_parallel, setup_logging, setup_worker
from atari.uvh5_files import (final_ms_name, find_converted_ms, find_fields, find_time_ids, flagging_jobs, prepare_iers,
                              group_by_lo, read_lo)
from atari.write_casa_scripts import (channel_selection, deselect_antennas, write_flag_antennas,
                                      write_parallel_calibration)
import glob
from functools import partial
import multiprocessing


def remove(*paths):
    # Delete files or folders, if they exist.
    for path in paths:
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)


def folder_size(path):
    # Total size in bytes of the files in a folder (e.g. a measurement set).
    return sum(os.path.getsize(os.path.join(root, name)) for root, _, names in os.walk(path) for name in names)


def available_memory():
    # Memory available for new processes, in bytes (Linux: MemAvailable).
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) * 1024
    return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_AVPHYS_PAGES')


def flag_zeros(ms):
    fraction = fix_scans.flag_zero_visibilities(ms)
    logger.info('Flagged ' + format(100 * fraction, '.1f') + '% of the data, which was exactly zero '
                '(dead antennas, feeds or LOs)')


def antenna_ids(ant_names, flagants):
    # The row numbers of the named antennas, as CASA's antenna selection
    # expects, e.g. '0,5'. Empty if none of them are in the MS.
    return ','.join(str(i) for i in range(len(ant_names)) if ant_names[i] in flagants)


def flagged_everywhere(myms):
    # For each channel, whether it is flagged in every row and polarisation
    # of myms (which holds a single spw). Read in chunks of rows, since FLAG
    # for a full observation is large.
    with table(myms, ack=False) as t:
        flagged = None
        for start in range(0, t.nrows(), 100000):
            chunk = t.getcol('FLAG', startrow=start, nrow=100000).all(axis=(0, 2))
            flagged = chunk if flagged is None else flagged & chunk
    return flagged


def parallel_file_conversion(timeID, mydata):

    for folder in glob.glob(mydata + '/uvh5*' + timeID + '*0001/'):

        # LoA-LoD become spw0-spw3 in this order (see find_converted_ms).
        for lo in ['LoA', 'LoB', 'LoC', 'LoD']:
            msname = folder.rstrip('/') + '_' + lo + '.ms'
            if os.path.isdir(msname):
                continue
            uvd = read_lo(folder, lo)
            if uvd is None:
                # This LO was not recorded.
                continue
            uvd.write_ms(msname)
            fix_scans.fix_spw(msname)
            logger.debug('Converted ' + msname)

    # The field name, to show progress with.
    return '_'.join(os.path.basename(folder.rstrip('/')).split('_')[4:-1])


# A target's nearest gain calibrator further than this (degrees) is warned
# about: it usually means the intended one is missing from the data or named
# unexpectedly. In the 2026-09 to 11 tracks ours were 6.4-8.0 deg away
# (AT2026yeh: 0038+416 6.4, 0119+321 7.1; VTJ1906+0849: 1922+155 7.8;
# VTJ0647+0422: 0656-033 8.0).
MAX_GAIN_CAL_SEPARATION = 15


def check_fields(names, extra_calibrators):
    # Stop if calibration is impossible, before any slow steps.
    problems = calibrator_problems(names, extra_calibrators)
    if problems:
        for problem in problems:
            logger.error(problem)
        logger.info('Fields found: ' + ', '.join(names))
        sys.exit(1)


def main(argv=None):
    args = parse_args(argv)

    # Absolute, because the generated scripts and CASA are run from other
    # folders. abspath keeps symlinks (e.g. a run's obs/ links) as they are.
    mydata = os.path.abspath(args.msname[0])
    casapath = args.casapath
    chanbin = args.chanbin
    flagants = args.flagants

    input_type = input_kind(mydata)
    if input_type is None:
        sys.exit('Error: ' + mydata + ' is neither a measurement set (.ms) nor a folder of uvh5 files.')
    # Everything ATARI writes goes in this folder, beside the data, so the
    # folder atari-setup is run from is never touched.
    outdir = output_folder(mydata, input_type)
    logdir = os.path.join(outdir, 'logs')
    logfile = setup_logging(logdir, args.verbose)
    logger.info('Log: ' + str(logfile))
    logger.debug('Working from ' + os.getcwd())
    logger.debug('Arguments: ' + str(vars(args)))

    gc_script = os.path.join(outdir, '1GC_.py')
    gc_runner = os.path.join(outdir, '1GC_.sh')
    image_script = os.path.join(outdir, 'image_.sh')
    combine_script = os.path.join(outdir, 'combine_command.py')
    flag_script = os.path.join(outdir, 'flag_command.py')

    # Scripts already here belong to an earlier run, whose split folders
    # would make this one fail later anyway: stop now rather than delete them.
    for script in [gc_script, gc_runner, image_script]:
        if os.path.exists(script):
            logger.error(outdir + ' already contains ' + os.path.basename(script) + ' from an earlier run. '
                         'Use a new folder, or delete the earlier outputs.')
            sys.exit(1)

    # Temporary scripts a crashed run may have left.
    remove(combine_script, flag_script, *glob.glob(os.path.join(outdir, 'concat_command_Lo?.py')),
           *glob.glob(os.path.join(outdir, 'avg_command_Lo?.py')))

    # different file managing depending on input, but we want to end up with a measurement set
    # with a consistent file structure.
    if input_type == 'uvh5':
        logger.info('Starting with folder: ' + mydata)
        # CONVERT TO MEASUREMENT SET FIRST
        check_fields(find_fields(mydata), args.calibrators)
        timeIDs = find_time_ids(mydata)
        # The combined, flagged and averaged measurement set, e.g.
        # 61294_AT2026yeh.ms.
        final_ms = os.path.join(mydata, final_ms_name(mydata, args.calibrators))

        # Before the workers fork, so they inherit an up-to-date table (#46).
        prepare_iers()
        logger.info('Converting ' + str(len(timeIDs)) + ' scans to measurement sets...')
        progress = Progress(len(timeIDs), 'Converting scans')
        with multiprocessing.Pool(initializer=setup_worker, initargs=(logfile,)) as pool:
            # In the order they finish, to show progress as it happens.
            for field in pool.imap_unordered(partial(parallel_file_conversion, mydata=mydata), timeIDs):
                progress.update(field)

        by_lo = group_by_lo(find_converted_ms(mydata))
        with table(next(iter(by_lo.values()))[0] + '/ANTENNA/', ack=False) as t:
            ant_names = t.getcol('NAME')

        flagants = antenna_ids(ant_names, flagants)

        # Each LO is combined, zero-flagged, flagged with aoflagger and
        # averaged on its own, the LOs in parallel (issue #40): four ~40 GB
        # MSs instead of one ~160 GB one, so the single-threaded CASA steps run
        # side by side and each LO fits in memory for aoflagger. aoflagger
        # treats each spectral window on its own, so the flags are the same as
        # for one combined MS (2026-09-18 p060: 0.000% of samples differ). The
        # averaged LOs are then combined into the final MS, so everything
        # after this is unchanged.
        los = list(by_lo)
        tmp = {lo: os.path.join(mydata, lo + '_tmp.ms') for lo in los}
        tmp2 = {lo: os.path.join(mydata, lo + '_tmp2.ms') for lo in los}  # without --flagants antennas
        avg = {lo: os.path.join(mydata, lo + '_avg.ms') for lo in los}
        work = tmp2 if flagants != '' else tmp
        casa = casapath + ' --nologger --log2term --nologfile -c '

        jobs = []
        for lo in los:
            script = os.path.join(outdir, 'concat_command_' + lo + '.py')
            with open(script, 'w') as f:
                f.write('concat(vis=' + str(by_lo[lo]) + ', concatvis=\'' + tmp[lo] + '\')')
                if flagants != '':
                    f.write('\nmstransform(vis=\'' + tmp[lo] + '\', outputvis=\'' + tmp2[lo] + '\', antenna=\''
                            + deselect_antennas(flagants) + '\', datacolumn=\'DATA\')')
            jobs.append((lo, casa + script, os.path.join(logdir, 'casa_concat_' + lo + '.log'), [tmp[lo], work[lo]]))
        run_parallel(jobs, 'Combining the scans of each LO with CASA', len(los), cwd=logdir)
        # The converted per-scan, per-LO files are now all in the per-LO MSs
        # (run_parallel stops above if a concat failed). The raw uvh5 files
        # can always be converted again, so free their space now.
        converted = [path for paths in by_lo.values() for path in paths]
        remove(*converted)
        if flagants != '':
            remove(*tmp.values())
        logger.debug('Deleted the ' + str(len(converted)) + ' converted measurement sets')

        # Before aoflagger and the channel averaging, so zeros are never
        # averaged together with real data.
        with multiprocessing.Pool(len(los), initializer=setup_worker, initargs=(logfile,)) as pool:
            results = pool.map(fix_scans.flag_zeros_and_find_antennas, [work[lo] for lo in los])
        fractions = [fraction for fraction, present, with_data in results]
        logger.info('Flagged the data that was exactly zero (dead antennas, feeds or LOs): '
                    + ', '.join(lo + ' ' + format(100 * f, '.1f') + '%' for lo, f in zip(los, fractions)))

        # Antennas that recorded nothing at all (exact zeros in every LO,
        # channel and correlation) are left out when averaging (issue #38):
        # their data are all flagged anyway, and with N^2 baselines even two
        # of 28 antennas are 13% of the data (2026-11-24 p060: 1k and 5e).
        # Only antennas dead everywhere, so every LO keeps the same antennas;
        # one with a dead feed or LO keeps its good data, its zeros flagged.
        dead = sorted(set().union(*[present for f, present, w in results])
                      - set().union(*[with_data for f, p, with_data in results]))
        if dead:
            logger.info('Antennas with no data in any LO, left out: ' + ', '.join(dead))
        if args.refant in dead:
            logger.error('Reference antenna ' + args.refant + ' recorded no data (exact zeros in every LO). '
                         'Choose another with --refant.')
            sys.exit(1)

        # As many aoflaggers at once as fit in memory. Threads are not fixed:
        # with -j set per job, the last LO kept a share of the cores while it
        # ran alone (26 instead of ~17 min on 2026-09-18).
        aoflagger_jobs = flagging_jobs([folder_size(work[lo]) for lo in los], available_memory())
        run_parallel([(lo, 'aoflagger -v ' + work[lo],
                       os.path.join(logdir, 'aoflagger_' + lo + '.log'), ()) for lo in los],
                     'Flagging each LO with aoflagger', aoflagger_jobs, line_buffered=True, cwd=outdir)

        jobs = []
        for lo in los:
            script = os.path.join(outdir, 'avg_command_' + lo + '.py')
            with table(work[lo] + '/ANTENNA', ack=False) as t:
                leave_out = antenna_ids(t.getcol('NAME'), dead)
            with open(script, 'w') as f:
                f.write('mstransform(vis=\'' + work[lo] + '\', outputvis=\'' + avg[lo]
                        + '\', chanaverage=True, chanbin=' + chanbin + ' , datacolumn=\'DATA\''
                        + (', antenna=\'' + deselect_antennas(leave_out) + '\'' if leave_out else '') + ')')
            jobs.append((lo, casa + script, os.path.join(logdir, 'casa_average_' + lo + '.log'), [avg[lo]]))
        run_parallel(jobs, 'Averaging the channels of each LO with CASA', len(los), cwd=logdir)
        remove(*work.values())

        # Combine the averaged LOs (LoA-LoD become spw0-spw3, in this order),
        # sorted by time so that the scans are renumbered as before.
        with open(combine_script, 'w') as f:
            f.write('concat(vis=' + str([avg[lo] for lo in los]) + ', concatvis=\'' + final_ms + '\', timesort=True)')
        run(casa + combine_script, os.path.join(logdir, 'casa_combine.log'), 'Combining the averaged LOs with CASA',
            outputs=[final_ms], cwd=logdir)
        remove(*avg.values())
        remove(*glob.glob(os.path.join(outdir, 'concat_command_Lo?.py')),
               *glob.glob(os.path.join(outdir, 'avg_command_Lo?.py')), combine_script)
        fix_scans.fix_scans(final_ms)

        # A few zeros can be left unflagged after aoflagger and the
        # averaging (11 of 85,000 samples in the test data), so check again.
        fraction = fix_scans.flag_zero_visibilities(final_ms)
        logger.debug('Flagged ' + format(100 * fraction, '.3f') + '% more of the data, exactly zero after averaging')

        mydata = final_ms
        logger.info('Combined measurement set: ' + final_ms)

    else:
        logger.info('Starting with measurement set: ' + mydata)
        flag_zeros(mydata)
        with table(mydata + '/ANTENNA/', ack=False) as t:
            ant_names = t.getcol('NAME')

        flagants = antenna_ids(ant_names, flagants)

        if flagants != '':
            # write_flag_antennas appends, so start from an empty file.
            remove(flag_script)
            write_flag_antennas(mydata, flagants, flag_script)
            run(casapath + ' --nologger --log2term --nologfile -c ' + flag_script,
                os.path.join(logdir, 'casa_flagants.log'),
                'Flagging antennas ' + ','.join(args.flagants) + ' with CASA', cwd=logdir)
            remove(flag_script)

    myms = mydata

    # Look the reference antenna up in the measurement set that is
    # calibrated, i.e. after any --flagants antennas were removed.
    with table(myms + '/ANTENNA/', ack=False) as t:
        ant_names = t.getcol('NAME')
    try:
        refant = resolve_refant(args.refant, ant_names, args.flagants)
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)
    logger.info('Reference antenna: ' + ant_names[int(refant)] + ' (index ' + refant + ')')

    with table(myms, ack=False) as t:
        scan_numbers = t.getcol('SCAN_NUMBER')

    if len(set(scan_numbers)) == 1:
        logger.info('All rows have the same scan number, so renumbering the scans.')
        fix_scans.fix_scans(myms)
    else:
        logger.debug('Scan numbers are incremented correctly.')

    with table(myms + '/DATA_DESCRIPTION/', ack=False) as t:
        spw_ids = t.getcol('SPECTRAL_WINDOW_ID')
    with table(myms + '/SPECTRAL_WINDOW/', ack=False) as t:
        spw_freqs = t.getcol('REF_FREQUENCY') / 1.e9 # in GHz
    spws = dict(zip(spw_ids, spw_freqs))
    with table(myms + '/FIELD/', ack=False) as t:
        field_ids = t.getcol('SOURCE_ID')
        field_names = t.getcol('NAME')
        field_ras = t.getcol('DELAY_DIR').squeeze()
        field_decs = t.getcol('DELAY_DIR').squeeze()
    fields = dict(zip(field_ids, field_names))
    check_fields([name for name in field_names if classify_field(name) != 'SKIP'], args.calibrators)
    field_ras = dict(zip(field_ids, field_ras))
    field_decs = dict(zip(field_ids, field_decs))
    with table(myms, ack=False) as t:
        antenna_names = t.getcol('ANTENNA1')
        tstart = np.min(t.getcol('TIME'))
        tend = np.max(t.getcol('TIME'))
        tmean = np.average(t.getcol('TIME'))

    # determine flux calibrators, phase calibrators, sources
    myintents = []
    for key in fields:
        kind = classify_field(fields[key], args.calibrators)
        fields[key] = [fields[key], kind]
        if kind == 'FLUX_CAL':
            logger.info('Flux calibrator: ' + str(fields[key][0]))
            myintents.append('#FCAL')
        elif kind == 'PHASE_CAL':
            myintents.append('#GCAL')
        elif kind == 'TARGET':
            myintents.append('#TARGET')
        else:
            logger.info('Skipping field ' + fields[key][0])

    ordered_target_fields = []
    ordered_pcal_fields = []
    fcal_field = []

    def position(key):
        return SkyCoord(str(field_ras[key][0]) + ' ' + str(field_decs[key][1]), unit=(u.rad, u.rad))

    # Each target is calibrated with the gain calibrator nearest to it on the
    # sky (issue #19: every gain calibrator used to be accepted, so the last
    # in field order won). Schedules bookend each target's scans with its
    # gain calibrator, so this is also the nearest in time. check_fields
    # has already stopped if there is no gain calibrator at all.
    gain_keys = [key for key in fields if fields[key][1] == 'PHASE_CAL']
    for key in fields:
        if fields[key][1] == 'TARGET':
            target = position(key)
            separations = [target.separation(position(key2)).deg for key2 in gain_keys]
            nearest = int(np.argmin(separations))
            separation = separations[nearest]
            gain_name = fields[gain_keys[nearest]][0]
            logger.info('Gain calibrator for ' + fields[key][0] + ': ' + gain_name
                        + ' (' + format(separation, '.1f') + ' deg away)')
            if separation > MAX_GAIN_CAL_SEPARATION:
                logger.warning('The nearest gain calibrator to ' + fields[key][0] + ', ' + gain_name + ', is '
                               + format(separation, '.1f') + ' deg away (more than ' + str(MAX_GAIN_CAL_SEPARATION)
                               + ' deg): check that the right gain calibrator is in the data and named as '
                               'expected; a distant one calibrates the target poorly.')
            ordered_target_fields.append(fields[key][0])
            ordered_pcal_fields.append(gain_keys[nearest])
        if fields[key][1] == 'FLUX_CAL':
            fcal_field.append(key)
    # Every flux calibrator is used (a track often has one at each end;
    # issue #44), in field order.
    fcal_names = [fields[key][0] for key in fcal_field]

    myintents = np.array(myintents)
    myintents = np.asarray(['AMPLITUDE'])
    with table(mydata, readonly=False, ack=False) as t:
        mystates = t.getcol('STATE_ID')
        t.putcol('STATE_ID', np.zeros(len(mystates)) + 1)

    with table(mydata + '/STATE', readonly=False, ack=False) as t:
        t.putcol('OBS_MODE', ['TEST','TEST','TEST', 'TEST', 'TEST'])

    field_matching = dict(zip(np.asarray(ordered_target_fields), np.asarray(ordered_pcal_fields)))

    FGC.write_dependencies(gc_script)
    split_scripts = []
    # image_.sh images the splits' fields several at a time (issue #41).
    write_imaging_header(image_script, logdir)

    vislist = []
    for key in fields:
        if fields[key][1] == 'TARGET':
            target_field_id = key
            tm = table(mydata, ack=False)
            t = table(mydata + '/SOURCE', ack=False)
            for i, item in enumerate(t.getcol('NAME')):
                if item == fields[key][0]:
                    target_name = item
                    x = t.getcol('SPECTRAL_WINDOW_ID')[i]
                    y = [key, field_matching[fields[key][0]]] + fcal_field
                    t1 = casacore.tables.taql('SELECT FROM $tm WHERE (DATA_DESC_ID IN [SELECT SPECTRAL_WINDOW_ID FROM ::DATA_DESCRIPTION WHERE SPECTRAL_WINDOW_ID == $x])')
                    t2 = casacore.tables.taql('SELECT FROM $t1 WHERE FIELD_ID IN $y')
                    newdir  = '/'.join(mydata.split('/')[:-1]) + '/' + fields[key][0] + '_' + 'spw' + str(x) + '/'
                    outfile = newdir + fields[key][0] + '_' + 'spw' + str(x) + '.ms'
                    vislist.append(outfile)
                    logger.info('Splitting out ' + item + ' spw' + str(x) + ' with its calibrators...')
                    os.mkdir(newdir)
                    os.mkdir(newdir + 'IMAGES')
                    os.mkdir(newdir + 'CALIBRATION_TABLES')
                    os.mkdir(newdir + 'PLOTS')
                    t3 = t2.copy(outfile, True)
                    nrows = t3.nrows()
                    t1.close()
                    t2.close()
                    t3.close()

                    cell = ((sp.constants.c / (spws[x] * 1.e9)) / 300.) * (180. / sp.constants.pi) * 60. * 60. / 8.
                    imsize = ((sp.constants.c / (spws[x] * 1.e9)) / 6.1) * (180. / sp.constants.pi) * 60. * 60. / cell
                    imsize = int(2. ** (math.ceil(np.log2(imsize)) + 2))
                    g1_spw = channel_selection(x, flagged_everywhere(outfile))
                    logger.debug(outfile + ': ' + str(nrows) + ' rows, cell ' + format(cell, '.2f') + ' arcsec, imsize '
                                 + str(imsize) + ', G1 channels ' + (g1_spw or 'all'))

                    # Each split gets its own calibration script, so that
                    # 1GC_.sh can calibrate the splits in parallel; 1GC_.py
                    # runs them one after another.
                    split_script = newdir + '1GC.py'
                    split_scripts.append(split_script)
                    FGC.write_comments(split_script, item, x)

                    FGC.first_generation_calibration(outfile,
                                                     item,
                                                     fcal_names,
                                                     fields[field_matching[item]][0],
                                                     refant,
                                                     split_script,
                                                     newdir + 'CALIBRATION_TABLES/',
                                                     g1_spw=g1_spw)
                    with open(gc_script, 'a') as f:
                        f.write("exec(open('" + split_script + "').read())\n")

                    FGC.image_all_fields(outfile,
                                         key,
                                         fcal_field,
                                         field_matching[fields[key][0]],
                                         item,
                                         fcal_names,
                                         fields[field_matching[item]][0],
                                         image_script,
                                         imsize,
                                         cell,
                                         newdir + 'IMAGES/')

            t.close()
            tm.close()

    deep_dir = '/'.join(mydata.split('/')[:-1]) + '/' + '/DEEP_IMAGE/'
    os.mkdir(deep_dir)

    FGC.deep_image(
        vislist,
        target_field_id,
        image_script,
        imsize,
        cell,
        deep_dir,
        target_name)

    write_parallel_calibration(split_scripts, casapath, logdir, gc_runner,
                               min(len(split_scripts), os.cpu_count() or 1))

    logger.info('Wrote 1GC_.sh, 1GC_.py and image_.sh in ' + outdir + '. Next: bash ' + gc_runner
                + ' (calibrates the ' + str(len(split_scripts)) + ' splits in parallel; casa -c ' + gc_script
                + ' does them one after another), then bash ' + image_script
                + ' (images ' + str(IMAGE_JOBS) + ' at a time; ATARI_IMAGE_JOBS overrides)')


if __name__ == '__main__':
    main()
