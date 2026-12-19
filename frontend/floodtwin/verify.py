from model import *

tests = {}


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    tests[name] = True


from solver import advance


def pair(z, v, f=1, cap=0.0, release=0.0, boundary=0.0, dt=0.1, seconds=10):
    a = np.ones((1, 2))
    o = a * 0
    v = np.array([v], float)
    st = o.copy()
    before = v.sum()
    l, k = advance(
        np.array([z], float),
        a,
        a * 0.03,
        np.array([[f]]),
        np.zeros((0, 2)),
        o + boundary,
        o,
        o,
        o,
        o + cap,
        o + release,
        seconds,
        dt,
        1.0,
        v,
        st,
    )
    assert abs(v.sum() + st.sum() + l.sum() - before) < 1e-10 and v.min() >= 0
    return v[0], st[0], l


for f in [1, 1.0, True]:
    check("downhill " + str(type(f)), pair([0.1, 0], [0.1, 0], f)[0][1] > 0)
check("lake at rest", np.allclose(pair([0.1, 0], [0.1, 0.2])[0], [0.1, 0.2]))
check("wall", pair([0, 0], [0.2, 0], 0)[0][1] == 0)
check("passage", pair([0, 0], [0.2, 0], 0.5)[0][1] > 0)
check("below sill", pair([0, 0.3], [0.2, 0])[0][1] == 0)
check("above sill", pair([0, 0.3], [0.4, 0])[0][1] > 0)
v, st, l = pair([0, 0], [0.2, 0], 0, 0.05, 0.001)
check(
    "storage overflow and discharge",
    np.allclose([v[0], st[0], l[4]], [0.1401, 0.05, 0.0099]),
)
# Independent integration of dh/dt = -h^(13/6)/n
exact = (0.1 ** (-7 / 6) + 7 / 6 * 2 / 0.03) ** (-6 / 7)
errors = [
    abs(pair([0, 0], [0.1, 0], 0, boundary=1.0, dt=d, seconds=2.0)[0][0] - exact)
    for d in [0.02, 0.01, 0.005, 0.0025]
]
check(
    "outlet analytical solution",
    all(x > y for x, y in zip(errors, errors[1:])) and errors[-1] / exact < 0.005,
)
a = np.ones((10, 10))
o = a * 0
p = dict(
    cell_size_m=1.0,
    active=a.astype(bool),
    valid=a.astype(bool),
    open_fraction=a,
    elevation=o,
    manning_n=a * 0.03,
    infiltration_mm_h=o,
    east_open_fraction=a[:, :-1],
    south_open_fraction=a[:-1],
    boundary_open_fraction=np.zeros((4, 10, 10)),
)
for rate, loss, vol in [(50, 0, 5), (0, 0, 0), (50, 90, 0)]:
    p["infiltration_mm_h"] = a * loss
    r = simulate(p, rate, 3600, 0, 3600, 10, True)
    check(
        f"basin {rate} loss {loss}",
        np.allclose(r["depth"][-1], vol / 100)
        and abs(r["metrics"][-1]["surface_m3"] - vol) < 1e-9,
    )


import struct
from collections import deque

f = open("web/campus.glb", "rb")
f.seek(12)
n, t = struct.unpack("II", f.read(8))
nodes = json.loads(f.read(n))["nodes"]
report = {}
for tag in ["1m", "05m"]:
    data = np.load("hydraulic_domain_" + tag + ".npz")
    a = data["active"]
    d = float(data["cell_size_m"])
    east = data["east_open_fraction"]
    south = data["south_open_fraction"]
    z, x = (np.indices(a.shape) + 0.5) * d
    results = {}
    for obj in nodes:
        e = obj.get("extras", {})
        if "passage_xz" not in e:
            continue
        along, cross = (z, x) if e["axis"] == "z" else (x, z)
        dist = cross - e["centerline_m"]
        r = e["width_m"] / 2
        ok = a & (along > e["start_m"]) & (along < e["end_m"]) & (abs(dist) < r + 2 * d)
        queue = deque(zip(*np.where(ok & (dist < -r))))
        visited = set(queue)
        success = False
        while queue:
            i, j = queue.popleft()
            if dist[i, j] > r:
                success = True
                break
            for ii, jj, face in [
                (i + 1, j, south[i, j]),
                (i - 1, j, south[i - 1, j]),
                (i, j + 1, east[i, j]),
                (i, j - 1, east[i, j - 1]),
            ]:
                if ok[ii, jj] and face > 0 and (ii, jj) not in visited:
                    queue.append((ii, jj))
                    visited.add((ii, jj))
        results[obj["name"]] = success
    report[tag] = results
    print(tag, results)
    check(
        "rain partition " + tag,
        abs(np.load("catchment_" + tag + ".npy").sum() - data["valid"].sum() * d * d)
        < 1e-6,
    )
print(len(tests), "checks passed")
Path("results/tests.json").write_text(
    json.dumps(dict(checks=tests, bridge_crossings=report), indent=2)
)
