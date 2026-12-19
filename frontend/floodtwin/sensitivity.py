from solver import simulate
import numpy as np,json,sys
from pathlib import Path
name=sys.argv[1]
p=dict(np.load('hydraulic_domain_1m.npz'))
if name!='nearest':p['catchment']=np.load('catchment_1m.npy')
if name=='rough':p['manning_n']*=1.3
if name=='smooth':p['manning_n']*=.7
opt={}
if name=='half_inlet':opt['drain']=np.load('sites.npz')['drain']*.004
r=simulate(p,60,900,300,30,.5,closed=name=='closed',adaptive=True,infiltration_factor={'wet':.25,'dry':1.75}.get(name,1),**opt)
rows=r['metrics']
assert all(abs(x['residual_m3'])<1e-5 for x in rows)
Path('results/sensitivity_'+name+'.json').write_text(json.dumps({'peak':max(x['wet_area_m2'] for x in rows),'volume':max(x['surface_m3'] for x in rows),'metrics':rows}))
