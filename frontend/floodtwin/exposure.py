"""Export wet clusters, road exposure and intervention locations as EPSG:4326 vectors."""
from pathlib import Path
import numpy as np,rasterio,json
from rasterio.warp import transform_geom
from rasterio.features import shapes
from rasterio.transform import from_origin
from scipy.ndimage import label,find_objects
tr=from_origin(779681,3307272,1,1)
p=np.load('hydraulic_domain_1m.npz')
def feature(geom,**kwargs):
    return dict(type='Feature',properties=kwargs,geometry=transform_geom('EPSG:32643','EPSG:4326',geom,precision=8))
def write(n,f):
    Path('results/'+n+'.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=f)))
for name in ['base0','plan7','era0','era7']:
    with rasterio.open('results/'+name+'_max_depth_m.tif') as s: h=s.read(1)
    labels,count=label(h>=.05); slices=find_objects(labels)
    wet=[];roads=[]
    for g,v in shapes(labels,mask=labels>0,transform=tr):
        sl=slices[int(v)-1];sel=labels[sl]==int(v)
        wet.append(feature(g,scenario=name,group=int(v),area_m2=float(p['open_fraction'][sl][sel].sum()),peak_m=float(h[sl][sel].max()),road_m2=float(p['road_fraction'][sl][sel].sum()),threshold_m=.05))
    for g,v in shapes(((h>=.05)&(p['road_fraction']>=.5)).astype('uint8'),transform=tr):
        if v:roads.append(feature(g,scenario=name,threshold_m=.05,road_fraction_min=.5))
    write(name+'_clusters',wet);write(name+'_roads',roads)
sites=np.load('sites.npz')
write('treatments',[feature(g,measure=k,assumed=True) for k in sites.files for g,v in shapes(sites[k].astype('uint8'),transform=tr) if v])
for file in Path('results').glob('*.geojson'):
    assert len(json.loads(file.read_text())['features'])
