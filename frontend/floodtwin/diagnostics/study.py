"""Controlled short-pulse checks. Run from project root with python -m diagnostics.study."""
import numpy as np,json
from pathlib import Path
from solver import simulate
def load(tag):
 p=dict(np.load('hydraulic_domain_'+tag+'.npz'))
 p['catchment']=np.load('catchment_'+tag+'.npy')
 return p
def block(x):
 return x.reshape(*x.shape[:-2],222,2,500,2).sum(axis=(-1,-3))
def repeat(x):
 return np.repeat(np.repeat(x,2,axis=0),2,axis=1)
def run(name,p,dt):
 r=simulate(p,60,60,30,5,dt)
 assert all(abs(m['residual_m3'])<1e-5 for m in r['metrics'])
 h=r['depth']
 a=p['active']*p['open_fraction']*float(p['cell_size_m'])**2
 summary={'step_s':dt,'peak_m3':max(m['surface_m3'] for m in r['metrics']),'rain_m3':r['metrics'][-1]['rain_m3'],'max_m':float(h.max()),'peak_extent_m2':{str(mm):float(((h>=mm/1000)*a).sum((1,2)).max()) for mm in [5,10,20,30,40,50,60,75,100]}}
 print(name,summary,flush=True)
 Path('diagnostics/'+name+'.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
 import sys
 c=load('1m');f=load('05m');name=sys.argv[1]
 if name=='matchedRain':
  # Give each 1 m parent the same effective rainfall as its four children.
  from scipy.ndimage import distance_transform_edt
  area=block(f['catchment']);active=c['active'];near=distance_transform_edt(~active,return_distances=False,return_indices=True)
  c['catchment']=area*active
  np.add.at(c['catchment'],tuple(near),area*~active)
  assert abs(c['catchment'].sum()-area.sum())<1e-7
  run(name,c,.25)
 elif name=='matchedBed':
  # Diagnostic staircase only. Keep fine cells wherever coarse terrain is missing.
  f['elevation']=np.where(repeat(c['valid']),repeat(c['elevation']),f['elevation'])
  run(name,f,.25)
 elif name in ['coarse','fine','halfCoarse','halfFine']:
  run(name,c if name.lower().endswith('coarse') else f,.125 if name.startswith('half') else .25)
 else:raise ValueError(name)
