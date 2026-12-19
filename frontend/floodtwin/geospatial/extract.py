import argparse, hashlib, json, struct
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import Polygon, MultiPolygon, mapping
from shapely.ops import unary_union, transform
from shapely.validation import make_valid
from numba import njit

@njit
def sample(v,tri,res):
    a=np.full((round(222/res),round(500/res)),np.nan)
    for ids in tri:
        p,q,r=v[ids[0]],v[ids[1]],v[ids[2]]
        den=(q[2]-r[2])*(p[0]-r[0])+(r[0]-q[0])*(p[2]-r[2])
        if abs(den)<1e-12: continue
        for i in range(max(0,int(np.ceil(min(p[2],q[2],r[2])/res-.5))),min(a.shape[0],int(np.floor(max(p[2],q[2],r[2])/res-.5))+1)):
            for k in range(max(0,int(np.ceil(min(p[0],q[0],r[0])/res-.5))),min(a.shape[1],int(np.floor(max(p[0],q[0],r[0])/res-.5))+1)):
                x=(k+.5)*res; z=(i+.5)*res
                u=((q[2]-r[2])*(x-r[0])+(r[0]-q[0])*(z-r[2]))/den
                w=((r[2]-p[2])*(x-r[0])+(p[0]-r[0])*(z-r[2]))/den
                if min(u,w,1-u-w)>=-1e-9: a[i,k]=211+u*p[1]+w*q[1]+(1-u-w)*r[1]
    return a

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('glb',type=Path); ap.add_argument('--out',type=Path,default=Path('outputs')); args=ap.parse_args(); out=args.out; out.mkdir(parents=True,exist_ok=True)
    b=args.glb.read_bytes(); sha=hashlib.sha256(b).hexdigest(); assert sha=='2ef4920f80b6ac4531adb148184633effbaf323cee1805fc43fa6daae52fa44c','Unexpected master version'
    magic,ver,total=struct.unpack_from('<4sII',b); assert (magic,ver,total)==(b'glTF',2,len(b)); n,t=struct.unpack_from('<II',b,12); j=json.loads(b[20:20+n]); binary=memoryview(b)[28+n:];
    def acc(i):
        a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]); width={'SCALAR':1,'VEC3':3}[a['type']]; return np.ndarray((a['count'],width),dtype=dt,buffer=binary,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',width*dt.itemsize),dt.itemsize)).copy()
    node=next(n for n in j['nodes'] if n.get('name')=='terrain'); assert not any(k in node for k in ('matrix','translation','rotation','scale')); assert j['nodes'].index(node) in j['scenes'][0]['nodes']; p=j['meshes'][node['mesh']]['primitives'][0]; v=acc(p['attributes']['POSITION']); tri=acc(p['indices']).reshape(-1,3); assert len(v)==180947 and len(tri)==361058 and tri.max()<len(v)
    np.savez_compressed(out/'terrain_tin.npz',positions=v,triangles=tri)
    features=[]; groups={}
    def add(kind,id,rings):
        if not rings:return
        g=unary_union([make_valid(Polygon(poly[0],poly[1:])) for poly in rings if poly and len(poly[0])>=4]); g=transform(lambda x,y,z=None:(np.asarray(x)+779681,3307272-np.asarray(y)),g); groups.setdefault(kind,[]).append(g); features.append({'type':'Feature','geometry':mapping(g),'properties':{'kind':kind,'id':id,'source':'GLB metadata','confidence':'estimated' if kind in ('building','roof','passage','uncertain_road') else 'source-derived'}})
    for k in ('road','uncertain_road','lawn','photo_interior'): add(k,k,node['extras'][k+'_xz'])
    for nd in j['nodes']:
        e=nd.get('extras',{}); name=nd.get('name','')
        for k,key in [('building','footprint_estimate_xz'),('roof','source_roof_xz'),('passage','passage_xz')]:
            if key in e:add(k,name,e[key])
    import pyproj
    from shapely.geometry import shape
    tf=pyproj.Transformer.from_crs(32643,4326,always_xy=True).transform
    (out/'features.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[dict(f,geometry=mapping(transform(tf,shape(f['geometry'])))) for f in features]}))
    stats={}
    for res in (1.,.5):
        a=sample(v.astype('float64'),tri,res); valid=np.isfinite(a); tr=from_origin(779681,3307272,res,res); tag='1m' if res==1 else '05m'
        def write(name,arr,nodata):
            with rasterio.open(out/f'{name}_{tag}.tif','w',driver='GTiff',height=a.shape[0],width=a.shape[1],count=1,dtype=arr.dtype,crs='EPSG:32643',transform=tr,nodata=nodata,compress='deflate') as dst:dst.write(arr,1)
        write('terrain_dem',np.where(valid,a,-9999).astype('float32'),-9999); write('valid',valid.astype('uint8'),None)
        masks={k:rasterize([(g,1) for g in gs],out_shape=a.shape,transform=tr,dtype='uint8').astype(bool)&valid for k,gs in groups.items()}
        for k,m in masks.items():write(k,m.astype('uint8'),None)
        blocked=masks['building']&~masks['passage']; write('blocked_candidate',blocked.astype('uint8'),None)
        dy,dx=np.gradient(a,res); slope=np.degrees(np.arctan(np.hypot(dx,dy))); write('slope_deg',np.where(np.isfinite(slope),slope,-9999).astype('float32'),-9999)
        stats[tag]={'shape':list(a.shape),'valid_cells':int(valid.sum()),'sampled_area_m2':float(valid.sum()*res**2),'height_range_m':[float(np.nanmin(a)),float(np.nanmax(a))],'candidate_blocked_cells':int(blocked.sum()),'mask_cells':{k:int(m.sum()) for k,m in masks.items()}}
    (out/'manifest.json').write_text(json.dumps({'master_sha256':sha,'crs':'EPSG:32643','origin_ENH_m':[779681,3307272,211],'vertical_reference':'unverified source heights; no correction','vertices':len(v),'triangles':len(tri),'feature_counts':{k:len(gs) for k,gs in groups.items()},'grids':stats,'limitations':['Cell-centre masks only; fractional coverage and face connectivity not yet verified','Slope uses finite differences; NoData near gaps','External sources not acquired']},indent=2))
if __name__=='__main__':main()
