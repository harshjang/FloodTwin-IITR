"""Build shared-cell comparisons at matched times. No rescaling of water depth."""
from pathlib import Path
import json,csv
import numpy as np
from scipy.ndimage import uniform_filter
import rasterio
from rasterio.warp import transform
from rasterio.transform import from_origin
def pack(a):return a.reshape(222,2,500,2).sum((1,3))
p=np.load('hydraulic_domain_1m.npz');q=np.load('hydraulic_domain_05m.npz')
A=p['active']*p['open_fraction'];B=q['active']*q['open_fraction']*.25
y,x=np.indices(A.shape)
with rasterio.open('geospatial/outputs/photo_interior_1m.tif') as f:inside=f.read(1)>0
rows=[];points=[];info={}
for key,c,f in [('pulse','check1m','check05m'),('storm','base0','fine')]:
 a=np.load('results/'+c+'.npz');b=np.load('results/'+f+'.npz')
 assert np.array_equal(a['times'],b['times'])
 h=a['depth'];g=b['depth']
 k=int(((h>=.05)*A).sum((1,2)).argmax())
 aw=A*(h[k]>=.05);bw=pack(B*(g[k]>=.05))
 overlap=np.minimum(aw,bw);union=np.maximum(aw,bw)
 delta=bw-aw;valid=(A>0)&(pack(B)>0)
 H=np.divide(pack(g[k]*B),pack(B),out=np.zeros_like(A),where=pack(B)>0)
 stats=dict(seconds=float(a['times'][k]),coarse_m2=float(aw.sum()),fine_m2=float(bw.sum()),overlap=float(overlap.sum()/union.sum()),threshold_m=.05)
 info[key]=stats
 print(key,stats)
 # Values are wet area per 1 m square. 0 = neither, 1 = both, 2 = coarse only, 3 = fine only.
 codes=((aw>0)*2+(bw>0)*3).astype('uint8');codes[codes==5]=1
 codes.tofile('web/'+key+'Grid.bin')
 with rasterio.open('diagnostics/'+key+'_extent.tif','w',driver='GTiff',width=500,height=222,count=3,crs='EPSG:32643',transform=from_origin(779681,3307272,1,1),dtype='float32',nodata=-9999,compress='deflate') as dst:
  for i,(value,title) in enumerate([(aw,'1 m wet area'),(bw,'0.5 m wet area'),(delta,'fine minus coarse')],1):
   dst.write(np.where((A+pack(B))>0,value,-9999).astype('float32'),i)
   dst.set_band_description(i,title+' (m2)')
  dst.update_tags(**stats)
 score=uniform_filter(abs(delta).astype(float),5)*25
 ok=valid&inside&p['connected']&(A>=.75)&(abs(delta)>.01)
 for j in range(1,9):
  if not ok.any():break
  r,col=np.unravel_index(np.argmax(np.where(ok,score,-1)),A.shape)
  E=779681.5+col;N=3307271.5-r
  lo,la=transform('EPSG:32643','EPSG:4326',[E],[N])
  item=dict(id=key.upper()[0]+str(j).zfill(2),event=key,seconds=stats['seconds'],E_m=float(E),N_m=float(N),longitude=lo[0],latitude=la[0],coarse_depth_cm=round(float(h[k,r,col])*100,2),fine_mean_cm=round(float(H[r,col])*100,2),coarse_wet_m2=round(float(aw[r,col]),3),fine_wet_m2=round(float(bw[r,col]),3),local_difference_m2=round(float(score[r,col]),3),target='Check road crossfall and inlet' if p['road_fraction'][r,col]>=.5 else 'Check ground level and runoff path')
  rows.append(item);points.append(dict(type='Feature',properties=item,geometry=dict(type='Point',coordinates=[lo[0],la[0]])))
  ok&=(y-r)**2+(x-col)**2>=15**2
Path('web/gridReport.json').write_text(json.dumps(dict(stats=info,points=rows)))
Path('diagnostics/survey.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=points)))
with open('diagnostics/survey.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0])+['observed_utc','survey_height_m','datum','observed_depth_cm','inlet_condition','photo_id','notes']);w.writeheader();w.writerows(rows)
print(len(rows))
