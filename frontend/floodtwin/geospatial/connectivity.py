"""Provisional hydraulic domain: subcell quadrature and wall-aware shared faces."""
import json, hashlib
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from pyproj import Transformer
from scipy.ndimage import label
from affine import Affine
import shapely

OUT=Path(__file__).parent/'outputs'

def run():
    features=json.loads((OUT/'features.geojson').read_text())['features']
    tf=Transformer.from_crs(4326,32643,always_xy=True).transform
    groups={}
    for f in features:
        groups.setdefault(f['properties']['kind'],[]).append((f['properties']['id'],shapely.make_valid(transform(tf,shape(f['geometry'])))))
    g={k:unary_union([v for _,v in vs]) for k,vs in groups.items()}
    wall=g['building'].difference(g['passage']); shapely.prepare(wall)
    report={}
    for tag in ['1m','05m']:
        with rasterio.open(OUT/f'terrain_dem_{tag}.tif') as ds:
            z=ds.read(1); valid=z!=ds.nodata; tr=ds.transform; profile=ds.profile
        nr,nc=z.shape; d=tr.a; k=8
        def mask(geom):return rasterize([(geom,1)],out_shape=(nr*k,nc*k),transform=tr*Affine.scale(1/k),dtype='uint8').astype(bool)
        def frac(m):return m.reshape(nr,k,nc,k).mean(axis=(1,3)).astype('float32')*valid
        b=mask(wall); free=~b; classes=[]
        for name in ['road','uncertain_road','lawn']:
            m=mask(g[name])&free; classes.append(frac(m)); free &= ~m
        classes.append(frac(free)); blocked=frac(b); area=sum(classes); active=valid&(area>=0.125)
        # Shared face open length from 8 midpoint samples. Also reject paths crossing walls between cell centres.
        def faces(axis):
            if axis==1:
                r,c=np.indices((nr,nc-1)); x=tr.c+(c+1)*d; y=tr.f-(r+.5)*d; pair=active[:,:-1]&active[:,1:]
            else:
                r,c=np.indices((nr-1,nc)); x=tr.c+(c+.5)*d; y=tr.f-(r+1)*d; pair=active[:-1,:]&active[1:,:]
            f=np.zeros(x.shape,dtype='float32')
            for j in range(k):
                off=((j+.5)/k-.5)*d
                f+=~shapely.contains_xy(wall,x+(off if axis==0 else 0),y+(off if axis==1 else 0))
            # Conservative centre-to-centre barrier test, including thin walls.
            ids=np.where(pair&(f>0)); xx=x[ids]; yy=y[ids]; dx=d/2 if axis==1 else 0; dy=d/2 if axis==0 else 0
            lines=shapely.linestrings(np.stack([np.stack([xx-dx,yy-dy],axis=-1),np.stack([xx+dx,yy+dy],axis=-1)],axis=1))
            pair[ids] &= ~shapely.intersects(wall,lines)
            return f/k*pair
        east=faces(1); south=faces(0)
        # Only rectangle perimeter is eligible for free outflow; internal holes closed.
        boundary=np.zeros((4,nr,nc),dtype='float32'); boundary[0,0,:]=active[0,:]*area[0,:]; boundary[1,:,-1]=active[:,-1]*area[:,-1]; boundary[2,-1,:]=active[-1,:]*area[-1,:]; boundary[3,:,0]=active[:,0]*area[:,0]
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        ids=np.arange(nr*nc).reshape(nr,nc); a=np.r_[ids[:,:-1][east>0],ids[:-1,:][south>0]]; bb=np.r_[ids[:,1:][east>0],ids[1:,:][south>0]]
        graph=coo_matrix((np.ones(len(a)),(a,bb)),shape=(ids.size,ids.size)).tocsr(); _,lab=connected_components(graph,directed=False); lab=lab.reshape(z.shape)
        outlets=np.unique(lab[boundary.sum(axis=0)>0]); connected=active&np.isin(lab,outlets)
        passages=[]
        for name,geom in groups['passage']:
            m=frac(mask(geom))>0; e=(m[:,:-1]&m[:,1:]&(east>0)).sum(); s=(m[:-1,:]&m[1:,:]&(south>0)).sum(); passages.append({'id':name,'active_overlap_cells':int((m&active).sum()),'internal_open_faces':int(e+s),'outlet_connected_overlap_cells':int((m&connected).sum()),'through_passage_verified':False})
        # Explicitly assumed parameters, not calibrated or sourced measurements.
        n=np.divide(sum(c*v for c,v in zip(classes,[.016,.025,.045,.035])),area,out=np.zeros_like(area),where=area>0)
        infil=np.divide(sum(c*v for c,v in zip(classes,[0,2,15,5])),area,out=np.zeros_like(area),where=area>0)
        assert np.max(np.abs(area+blocked-valid))<1e-6
        assert not np.any(east[~(active[:,:-1]&active[:,1:])]); assert not np.any(south[~(active[:-1,:]&active[1:,:])])
        np.savez_compressed(OUT/f'hydraulic_domain_{tag}.npz',elevation=z,valid=valid,active=active,open_fraction=area,blocked_fraction=blocked,east_open_fraction=east,south_open_fraction=south,boundary_open_fraction=boundary,road_fraction=classes[0],uncertain_road_fraction=classes[1],lawn_fraction=classes[2],other_fraction=classes[3],manning_n=n,infiltration_mm_h=infil,connected=connected,cell_size_m=d)
        for name,arr in [('open_fraction',area),('wall_fraction',blocked),('hydraulic_active',active.astype('float32')),('outlet_connected',connected.astype('float32'))]:
            with rasterio.open(OUT/f'{name}_{tag}.tif','w',**dict(profile,dtype='float32',nodata=None)) as ds:ds.write(arr,1)
        report[tag]={'active_cells':int(active.sum()),'open_area_m2':float(area.sum()*d*d),'active_area_m2':float(area[active].sum()*d*d),'outlet_connected_cells':int(connected.sum()),'open_internal_faces':int((east>0).sum()+(south>0).sum()),'passages':passages,'fraction_partition_check':'pass','inactive_face_check':'pass'}
    (OUT/'connectivity_validation.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__':run()
