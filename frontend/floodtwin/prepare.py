import numpy as np, json, struct, hashlib, rasterio
from rasterio.features import rasterize
from affine import Affine
from scipy.ndimage import distance_transform_edt as edt

b = open("web/campus.glb", "rb").read()
assert (
    hashlib.sha256(b).hexdigest()
    == "2ef4920f80b6ac4531adb148184633effbaf323cee1805fc43fa6daae52fa44c"
)
nodes = json.loads(b[20 : 20 + struct.unpack_from("<I", b, 12)[0]])["nodes"]
buildings = [n["extras"] for n in nodes if "source_roof_xz" in n.get("extras", {})]
shapes = [
    (dict(type="MultiPolygon", coordinates=e[k]), e["building_id"])
    for k in ["footprint_estimate_xz", "source_roof_xz"]
    for e in buildings
]
for tag in ["1m", "05m"]:
    p = dict(np.load("hydraulic_domain_" + tag + ".npz"))
    d = float(p["cell_size_m"])
    a = p["active"]
    h, w = a.shape
    k = 8
    ids = rasterize(
        shapes, out_shape=(h * k, w * k), transform=Affine.scale(d / k), dtype="uint8"
    )
    valid = p["valid"]
    ids[~valid.repeat(k, 0).repeat(k, 1)] = 0
    areas = np.bincount(ids.ravel()) * (d / k) ** 2
    frac = (ids > 0).reshape(h, k, w, k).mean((1, 3))
    ground = (valid.astype(float) - frac) * d * d
    eligible = p["connected"] & (p["open_fraction"] >= 0.75) & (frac < 0.25)
    out = ground * a
    near = edt(~eligible, return_indices=True, return_distances=False)
    np.add.at(out, tuple(near), ground * ~a)
    # Allocate each roof's catchment over its adjacent two-metre ground strip.
    for i, area in enumerate(areas[1:], 1):
        if not area:
            continue
        m = ids[k // 2 :: k, k // 2 :: k] == i
        if not m.any():
            raise ValueError(i)
        r, c = np.where(m)
        margin = int(8 / d)
        sl = np.s_[
            max(0, r.min() - margin) : r.max() + margin,
            max(0, c.min() - margin) : c.max() + margin,
        ]
        dist = edt(~m[sl]) * d
        ok = eligible[sl]
        width = max(2, dist[ok].min())
        weights = ok * (dist <= width) * p["open_fraction"][sl].astype(float)
        out[sl] += area * weights / weights.sum()
    assert (
        np.isclose(out.sum(), valid.sum() * d * d, atol=1e-6, rtol=0)
        and not out[~a].any()
    )
    print(tag, areas[1:].sum(), out.sum(), out.max())
    np.save("catchment_" + tag + ".npy", out)
