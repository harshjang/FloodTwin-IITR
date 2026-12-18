import numpy as np
def generate(p, points):
    if not points: return dict(np.load('sites.npz'))
    valid=p['connected']&(p['open_fraction']==1)
    out={k:np.zeros_like(valid) for k in ['drain','pave','tank']}
    yy,xx=np.indices(valid.shape)
    for kind,i in points:
        y,x=divmod(i,500)
        eligible=valid.copy()
        if kind==2:eligible&=p['road_fraction']>.5
        if kind==4:eligible&=(p['road_fraction']==0)&(p['uncertain_road_fraction']==0)
        if not eligible[y,x]:raise ValueError('Ineligible site')
        zone=eligible&((yy-y)**2+(xx-x)**2<={1:0,2:12,4:6}[kind]**2)
        if any(np.any(zone&v) for v in out.values()):raise ValueError('Overlapping zones')
        out[{1:'drain',2:'pave',4:'tank'}[kind]]|=zone
    return out
if __name__=='__main__':
    import rasterio
    p=np.load('hydraulic_domain_1m.npz')
    a=p['connected']&(p['open_fraction']==1)
    eligible=a.astype('uint8')*(1+2*(p['road_fraction']>.5)+4*((p['road_fraction']==0)&(p['uncertain_road_fraction']==0)))
    eligible.astype('uint8').tofile('web/eligible.bin')
    (p['road_fraction']*64).astype('uint8').tofile('web/road.bin')
    with rasterio.open('geospatial/outputs/photo_interior_1m.tif') as ds:ds.read(1).astype('uint8').tofile('web/interior.bin')
