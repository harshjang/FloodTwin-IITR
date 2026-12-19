import json, numpy as np, shapely, pyproj
from shapely.ops import transform
from pathlib import Path
project=pyproj.Transformer.from_crs(4326,32643,always_xy=True).transform
y,x=np.indices((222,500))
valid=np.load('hydraulic_domain_1m.npz')['active']
rings={}
for f in json.loads(Path('geospatial/outputs/features.geojson').read_text())['features']:
    if f['properties']['kind']!='building':continue
    poly=transform(project,shapely.geometry.shape(f['geometry']))
    outside=poly.buffer(2).difference(poly)
    rings[f['properties']['id']]=np.flatnonzero(valid & shapely.contains_xy(outside,x+779681.5,3307271.5-y)).tolist()
assert len(rings)==59
Path('src/rings.json').write_text(json.dumps(rings,separators=(',',':')))
