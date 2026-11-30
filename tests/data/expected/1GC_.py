import numpy as np

##### AT2026yeh : Spectral Window 0 ######
flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='elevation',upperlimit=87)
flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='tfcrop')
flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='rflag')
setjy(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',standard='Perley-Butler 2017',usescratch=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',refant='3',calmode='p',solint='int',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0',gaintable=[],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='K',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0'],append=False)
bandpass(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',refant='3',solint='inf',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0'],bandtype='B',combine='',solnorm=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0'],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='0038+416',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0'],append=True)
fluxscale_result = fluxscale(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',caltable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G1',fluxtable='{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.fluxscale',reference='3c48',transfer=['0038+416'])
applycal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='3c48',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0'],gainfield=['3c48', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='0038+416',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',field='AT2026yeh',gaintable=['{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['linear', '', 'linear'],calwt=False)
flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='tfcrop',datacolumn='corrected')
flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='rflag',datacolumn='corrected')
statwt(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',datacolumn='corrected',field='AT2026yeh')
# Facts for the calibration check (atari.calibration_check)
import json, os
target_flags = flagdata(vis='{WORKDIR}/AT2026yeh_spw0/AT2026yeh_spw0.ms',mode='summary',field='AT2026yeh')
calibration_facts = {
    'target': 'AT2026yeh',
    'gain_cal': '0038+416',
    'tables_missing': [t for t in ['3c48.G0', '3c48.K0', '3c48.B0', '3c48.G1', '3c48.fluxscale'] if not os.path.isdir('{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/' + t)],
    'fluxscale': fluxscale_result,
    'target_flags': ({k: target_flags[k] for k in ('flagged', 'total')}
                     if isinstance(target_flags, dict) and 'total' in target_flags else None),
}
with open('{WORKDIR}/AT2026yeh_spw0/CALIBRATION_TABLES/calibration_facts.json', 'w') as facts_file:
    json.dump(calibration_facts, facts_file, indent=1,
              default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
##### AT2026yeh : Spectral Window 1 ######
flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='elevation',upperlimit=87)
flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='tfcrop')
flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='rflag')
setjy(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',standard='Perley-Butler 2017',usescratch=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',refant='3',calmode='p',solint='int',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0',gaintable=[],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='K',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0'],append=False)
bandpass(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',refant='3',solint='inf',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0'],bandtype='B',combine='',solnorm=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0'],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='0038+416',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0'],append=True)
fluxscale_result = fluxscale(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',caltable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G1',fluxtable='{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.fluxscale',reference='3c48',transfer=['0038+416'])
applycal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='3c48',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0'],gainfield=['3c48', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='0038+416',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',field='AT2026yeh',gaintable=['{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['linear', '', 'linear'],calwt=False)
flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='tfcrop',datacolumn='corrected')
flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='rflag',datacolumn='corrected')
statwt(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',datacolumn='corrected',field='AT2026yeh')
# Facts for the calibration check (atari.calibration_check)
import json, os
target_flags = flagdata(vis='{WORKDIR}/AT2026yeh_spw1/AT2026yeh_spw1.ms',mode='summary',field='AT2026yeh')
calibration_facts = {
    'target': 'AT2026yeh',
    'gain_cal': '0038+416',
    'tables_missing': [t for t in ['3c48.G0', '3c48.K0', '3c48.B0', '3c48.G1', '3c48.fluxscale'] if not os.path.isdir('{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/' + t)],
    'fluxscale': fluxscale_result,
    'target_flags': ({k: target_flags[k] for k in ('flagged', 'total')}
                     if isinstance(target_flags, dict) and 'total' in target_flags else None),
}
with open('{WORKDIR}/AT2026yeh_spw1/CALIBRATION_TABLES/calibration_facts.json', 'w') as facts_file:
    json.dump(calibration_facts, facts_file, indent=1,
              default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
##### AT2026yeh : Spectral Window 2 ######
flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='elevation',upperlimit=87)
flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='tfcrop')
flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='rflag')
setjy(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',standard='Perley-Butler 2017',usescratch=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',refant='3',calmode='p',solint='int',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0',gaintable=[],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='K',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0'],append=False)
bandpass(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',refant='3',solint='inf',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0'],bandtype='B',combine='',solnorm=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0'],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='0038+416',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0'],append=True)
fluxscale_result = fluxscale(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',caltable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G1',fluxtable='{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.fluxscale',reference='3c48',transfer=['0038+416'])
applycal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='3c48',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0'],gainfield=['3c48', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='0038+416',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',field='AT2026yeh',gaintable=['{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['linear', '', 'linear'],calwt=False)
flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='tfcrop',datacolumn='corrected')
flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='rflag',datacolumn='corrected')
statwt(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',datacolumn='corrected',field='AT2026yeh')
# Facts for the calibration check (atari.calibration_check)
import json, os
target_flags = flagdata(vis='{WORKDIR}/AT2026yeh_spw2/AT2026yeh_spw2.ms',mode='summary',field='AT2026yeh')
calibration_facts = {
    'target': 'AT2026yeh',
    'gain_cal': '0038+416',
    'tables_missing': [t for t in ['3c48.G0', '3c48.K0', '3c48.B0', '3c48.G1', '3c48.fluxscale'] if not os.path.isdir('{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/' + t)],
    'fluxscale': fluxscale_result,
    'target_flags': ({k: target_flags[k] for k in ('flagged', 'total')}
                     if isinstance(target_flags, dict) and 'total' in target_flags else None),
}
with open('{WORKDIR}/AT2026yeh_spw2/CALIBRATION_TABLES/calibration_facts.json', 'w') as facts_file:
    json.dump(calibration_facts, facts_file, indent=1,
              default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
##### AT2026yeh : Spectral Window 3 ######
flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='elevation',upperlimit=87)
flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='tfcrop')
flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='rflag')
setjy(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',standard='Perley-Butler 2017',usescratch=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',refant='3',calmode='p',solint='int',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0',gaintable=[],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',refant='3',calmode='ap',solint='inf',gaintype='K',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0'],append=False)
bandpass(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',refant='3',solint='inf',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0'],bandtype='B',combine='',solnorm=True)
gaincal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',spw='3:0~3;12~27',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0'],append=False)
gaincal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='0038+416',spw='3:0~3;12~27',refant='3',calmode='ap',solint='inf',gaintype='G',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G1',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0'],append=True)
fluxscale_result = fluxscale(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',caltable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G1',fluxtable='{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.fluxscale',reference='3c48',transfer=['0038+416'])
applycal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='3c48',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0'],gainfield=['3c48', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='0038+416',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['nearest', '', 'linear'],calwt=False)
applycal(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',field='AT2026yeh',gaintable=['{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.fluxscale','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.K0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.B0','{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/3c48.G0'],gainfield=['0038+416', '', ''],interp=['linear', '', 'linear'],calwt=False)
flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='tfcrop',datacolumn='corrected')
flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='rflag',datacolumn='corrected')
statwt(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',datacolumn='corrected',field='AT2026yeh')
# Facts for the calibration check (atari.calibration_check)
import json, os
target_flags = flagdata(vis='{WORKDIR}/AT2026yeh_spw3/AT2026yeh_spw3.ms',mode='summary',field='AT2026yeh')
calibration_facts = {
    'target': 'AT2026yeh',
    'gain_cal': '0038+416',
    'tables_missing': [t for t in ['3c48.G0', '3c48.K0', '3c48.B0', '3c48.G1', '3c48.fluxscale'] if not os.path.isdir('{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/' + t)],
    'fluxscale': fluxscale_result,
    'target_flags': ({k: target_flags[k] for k in ('flagged', 'total')}
                     if isinstance(target_flags, dict) and 'total' in target_flags else None),
}
with open('{WORKDIR}/AT2026yeh_spw3/CALIBRATION_TABLES/calibration_facts.json', 'w') as facts_file:
    json.dump(calibration_facts, facts_file, indent=1,
              default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
