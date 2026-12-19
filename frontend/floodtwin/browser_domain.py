"""Pack the 1 m hydraulic inputs for the public worker. Run from project root."""
from pathlib import Path
import gzip
import shutil
import numpy as np

def export(dest):
    if not Path('hydraulic_domain_1m.npz').exists():
        shutil.copyfile('web/domain.dat', dest/'domain.dat')
        shutil.copyfile('src/rain-worker.js',dest/'rain-worker.js')
        return
    p = np.load('hydraulic_domain_1m.npz')
    s = np.load('sites.npz')
    assert float(p['cell_size_m']) == 1 and p['active'].shape == (222, 500)
    fields = [p['elevation'], p['active']*p['open_fraction'], p['manning_n'],
              p['infiltration_mm_h'], np.pad(p['east_open_fraction'], ((0,0),(0,1))),
              np.pad(p['south_open_fraction'], ((0,1),(0,0))),
              p['boundary_open_fraction'].sum(axis=0), np.load('catchment_1m.npy'),
              p['road_fraction'], s['drain'], s['pave'], s['tank'],
              np.fromfile('web/eligible.bin', dtype='u1').reshape(222,500)]
    raw = np.stack(fields).astype('<f8').tobytes()
    (dest/'domain.dat').write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
    shutil.copyfile('src/rain-worker.js',dest/'rain-worker.js')
