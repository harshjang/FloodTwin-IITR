"""Static D4 priority-flood routing; no modification of source DEM."""
import heapq, json
from pathlib import Path
import numpy as np
import rasterio
from scipy.ndimage import binary_fill_holes, label
ROOT=Path(__file__).parent/'outputs'
D=[(-1,0),(0,1),(1,0),(0,-1)]
def route(z, active, exterior):
    nr,nc=z.shape; filled=z.copy(); parent=np.full(z.size,-1,np.int32); seen=~active.copy(); heap=[]; order=[]
    for r,c in zip(*np.where(active)):
        if any(not(0<=r+dr<nr and 0<=c+dc<nc) or exterior[r+dr,c+dc] for dr,dc in D):
            seen[r,c]=True; heapq.heappush(heap,(float(z[r,c]),r,c))
    while heap:
        h,r,c=heapq.heappop(heap); order.append(r*nc+c)
        for dr,dc in D:
            a,b=r+dr,c+dc
            if 0<=a<nr and 0<=b<nc and not seen[a,b]:
                seen[a,b]=True; filled[a,b]=max(h,z[a,b]); parent[a*nc+b]=r*nc+c; heapq.heappush(heap,(float(filled[a,b]),a,b))
    reachable=active & seen; acc=reachable.ravel().astype(np.float64)
    for i in reversed(order):
        if parent[i]>=0: acc[parent[i]]+=acc[i]
    return filled,parent,acc.reshape(z.shape),reachable

def run(tag):
    def read(name):
        with rasterio.open(ROOT/f'{name}_{tag}.tif') as s:return s.read(1)
    with rasterio.open(ROOT/f'terrain_dem_{tag}.tif') as s:z=s.read(1).astype(float); profile=s.profile; area=abs(s.transform.a*s.transform.e)
    valid=read('valid')==1; blocked=read('blocked_candidate')==1; active=valid & ~blocked; exterior=~binary_fill_holes(valid)
    f,p,a,reach=route(z,active,exterior); dep=np.maximum(f-z,0); labs,n=label(reach & (dep>0.01)); direction=np.zeros(z.shape,np.float32); nc=z.shape[1]
    for i in np.flatnonzero(p>=0):
        r,c=divmod(int(i),nc); rr,cc=divmod(int(p[i]),nc); direction[r,c]=D.index((rr-r,cc-c))+1
    def write(name,data):
        profile.update(dtype='float32',nodata=-9999,compress='deflate'); out=np.where(reach,data,-9999).astype('float32')
        with rasterio.open(ROOT/f'{name}_{tag}.tif','w',**profile) as s:s.write(out,1)
    for name,data in [('routing_spill_elevation',f),('depression_depth',dep),('contributing_area',a*area),('flow_direction_d4',direction),('depression_id',labs)]:write(name,data)
    roots=reach.ravel() & (p<0); assert abs(a.ravel()[roots].sum()-reach.sum())<1e-6; assert np.all(f[reach]>=z[reach]); assert np.all(reach.ravel()[p[p>=0]])
    return dict(active_cells=int(active.sum()),reachable_cells=int(reach.sum()),isolated_cells=int((active & ~reach).sum()),depression_cells=int((labs>0).sum()),depression_groups=int(n),depression_area_m2=float((labs>0).sum()*area),fill_volume_m3=float(dep[reach].sum()*area),max_fill_depth_m=float(dep[reach].max()),outlet_area_balance='pass')
if __name__=='__main__':
    z=np.array([[2.,2,2],[2,0,2],[2,2,2]]); f,p,a,r=route(z,np.ones_like(z,bool),np.zeros_like(z,bool)); assert f[1,1]==2 and a.ravel()[p<0].sum()==9
    result={tag:run(tag) for tag in ['1m','05m']}; (ROOT/'hydrology_validation.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
