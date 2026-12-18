import numpy as np, json, sys, time, csv
from solver import simulate
from pathlib import Path


def run(
    name,
    tag="1m",
    rate=60,
    duration=900,
    recession=300,
    mask=0,
    dt=0.5,
    adaptive=True,
    interval=30,
    capacity=8,
    depth=0.15,
    extra=20,
    progress=None,points=None,budget=10000,soil=1,pattern=0,
):
    p = dict(np.load("hydraulic_domain_" + tag + ".npz"))
    p["catchment"] = np.load("catchment_" + tag + ".npy")
    a = p["active"]
    d = float(p["cell_size_m"])
    opts = {}
    cost = 0
    if mask:
        assert tag == "1m"
        from layout import generate
        sites=generate(p,points)
        if mask & 1:
            opts["drain"] = sites["drain"] * capacity / 1000
            cost += int(sites["drain"].sum()) * 5
        if mask & 2:
            use = sites["pave"] * p["road_fraction"]
            p["infiltration_mm_h"] += use * extra
            p["manning_n"] += use * 0.009
            cost += float(use.sum()) * 0.05
        if mask & 4:
            cap = sites["tank"] * depth * p["open_fraction"].astype(float)
            opts.update(storage_capacity=cap, release=cap / 7200)
            cost += float(cap.sum()) * 2
    if cost>budget+1e-6:raise ValueError("Insufficient budget")
    if pattern:
        opts['series']=[(duration/2,rate*x) for x in ([1.5,.5] if pattern==1 else [.5,1.5])]
    opts['infiltration_factor']=[1.75,1,.25][soil]
    start = time.time()

    def report(t):
        if progress:
            Path("results/" + progress + ".txt").write_text(
                ("Plan " if mask else "Baseline ")
                + str(round(t * 100 / (duration + recession)))
                + "%"
            )

    r = simulate(
        p,
        rate,
        duration,
        recession,
        interval,
        dt,
        adaptive=adaptive,
        callback=report,
        **opts
    )
    rows = r["metrics"]
    frames = r["depth"]
    assert np.isfinite(frames).all() and frames.min() >= 0
    for row, frame in zip(rows, frames[1:]):
        assert abs(row["residual_m3"]) <= max(1e-7, row["rain_m3"] * 0.001)
        row["road_m2"] = float(p["road_fraction"][frame >= 0.05].sum() * d * d)
    summary = dict(
        name=name,
        tag=tag,
        rate=rate,
        duration=duration,
        recession=recession,
        mask=mask,
        credits=cost,points=points,soil=soil,pattern=pattern,budget=budget,
        capacity=capacity,
        depth=depth,
        extra=extra,
        steps=r["steps"],
        runtime=time.time() - start,
        area=r["area_m2"],
        peak=max(m["wet_area_m2"] for m in rows),
        volume=max(m["surface_m3"] for m in rows),
        maximum=float(frames.max()),
        residual=max(abs(m["residual_m3"]) for m in rows),
        dt=dt,
        adaptive=adaptive,
    )
    print(summary, flush=True)
    out = "results/" + name
    np.savez_compressed(out + ".npz", depth=frames, times=r["times"])
    if tag == "1m":
        assert frames.max() < 6.55
        np.rint(frames * 10000).astype("<u2").tofile("web/" + name + ".bin")
    with open(out + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    Path("web/" + name + ".json").write_text(
        json.dumps(dict(summary=summary, metrics=rows))
    )
    return summary


if __name__ == "__main__":
    for name in sys.argv[1:]:
        if name.startswith("check"):
            run(
                name,
                name[5:],
                duration=60,
                recession=30,
                dt=0.25,
                adaptive=False,
                interval=5,
            )
        elif name.startswith("era"):
            run(
                name,
                rate=9.2,
                duration=3600,
                recession=0,
                mask=int(name[-1]),
                interval=60,
            )
        elif name == "fine":
            run(name, "05m")
        else:
            run(name, mask=int(name[-1]))
