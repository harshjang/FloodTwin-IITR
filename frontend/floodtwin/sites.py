import numpy as np, json
from scipy.ndimage import uniform_filter

p = np.load("hydraulic_domain_1m.npz")
z = p["elevation"]
a = p["connected"] & (p["open_fraction"] == 1)
peak = np.load("results/base0.npz")["depth"].max(0)
y, x = np.indices(a.shape)
markers = []


def zones(kind, allowed, n, r):
    score = uniform_filter(np.where(allowed, peak, 0.0), size=2 * r + 1)
    candidates = allowed.copy()
    out = np.zeros_like(a)
    for i in range(n):
        j, k = np.unravel_index(np.where(candidates, score, -1).argmax(), a.shape)
        assert candidates[j, k]
        dist = (x - k) ** 2 + (y - j) ** 2
        out |= (dist <= r * r) & allowed
        candidates &= dist > (max(18, 2 * r)) ** 2
        markers.append([kind, float(k + 0.5), float(z[j, k] - 211), float(j + 0.5)])
    return out


drain = zones("Inlet", a, 8, 0)
pave = zones("Pavement", a & ~drain & (p["road_fraction"] > 0.5), 6, 12)
tank = zones(
    "Detention",
    a
    & ~drain
    & ~pave
    & (p["road_fraction"] == 0)
    & (p["uncertain_road_fraction"] == 0),
    3,
    6,
)
np.savez("sites.npz", drain=drain, pave=pave, tank=tank)
open("web/sites.json", "w").write(json.dumps(markers))
np.where(p["active"], z, -9999).astype("<f4").tofile("web/ground.bin")
print(drain.sum(), pave.sum(), tank.sum())
