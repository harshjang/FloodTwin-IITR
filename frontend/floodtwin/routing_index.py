import numpy as np, rasterio, gzip, base64, json
from pathlib import Path
def read(key):
    with rasterio.open('geospatial/outputs/'+key+'_1m.tif') as ds:return ds.read(1)
d=read('flow_direction_d4')
area=read('contributing_area')
for k,(shift,axis) in enumerate([(1,0),(-1,1),(-1,0),(1,1)],1):
    assert np.all(np.roll(area,shift,axis)[d==k]>area[d==k])
raw=np.maximum(0,d).astype('u1').tobytes()
Path('src/drainage.json').write_text(json.dumps(base64.b64encode(gzip.compress(raw,mtime=0)).decode()))
