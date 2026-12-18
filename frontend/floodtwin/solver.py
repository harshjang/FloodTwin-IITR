"""Conservative diffusive-wave prototype. SI units; scenario assumptions, not calibrated."""

import numpy as np
from numba import njit
from scipy.ndimage import distance_transform_edt


@njit(cache=True)
def advance(
    z,
    a,
    n,
    e,
    s,
    b,
    rain,
    infil,
    drain,
    cap,
    release,
    duration,
    dtmax,
    dx,
    v,
    storage,
    adaptive=False,
):
    nr, nc = z.shape
    t = 0.0
    ledger = np.zeros(5)
    steps = 0
    qe = np.zeros(e.shape, np.float64)
    qs = np.zeros(s.shape, np.float64)
    out = np.zeros_like(a)
    scale = np.ones_like(a)
    h = np.zeros_like(a)
    qb = np.zeros_like(a)
    while t < duration - 1e-9:
        dt = min(dtmax, duration - t)
        if adaptive:
            peak = 0.0
            for i in range(nr):
                for j in range(nc):
                    if a[i, j] > 0:
                        peak = max(peak, (v[i, j] + rain[i, j] * dt) / a[i, j])
            dt = min(dt, 0.45 * dx / np.sqrt(9.81 * max(peak, 1e-9)))
        for i in range(nr):
            for j in range(nc):
                if a[i, j] <= 0:
                    continue
                r = rain[i, j] * dt
                v[i, j] += r
                ledger[0] += r
                loss = min(v[i, j], infil[i, j] * dt)
                v[i, j] -= loss
                ledger[1] += loss
                loss = min(v[i, j], drain[i, j] * dt)
                v[i, j] -= loss
                ledger[2] += loss
                rel = min(storage[i, j], release[i, j] * dt)
                storage[i, j] -= rel
                ledger[4] += rel
                take = min(v[i, j], max(0.0, cap[i, j] - storage[i, j]))
                storage[i, j] += take
                v[i, j] -= take
                h[i, j] = v[i, j] / a[i, j]
        out[:, :] = 0.0
        qe[:, :] = 0.0
        qs[:, :] = 0.0
        qb[:, :] = 0.0
        for i in range(nr):
            for j in range(nc):
                if a[i, j] <= 0:
                    continue
                eta = z[i, j] + h[i, j]
                if j + 1 < nc and e[i, j] > 0:
                    other = z[i, j + 1] + h[i, j + 1]
                    delta = eta - other
                    depth = max(0.0, max(eta, other) - max(z[i, j], z[i, j + 1]))
                    q = (
                        np.sign(delta)
                        * e[i, j]
                        * dx
                        * depth ** (5 / 3)
                        * np.sqrt(abs(delta) / dx)
                        / ((n[i, j] + n[i, j + 1]) / 2)
                    )
                    q = (
                        0.0
                        if depth < 1e-8 or a[i, j + 1] <= 0
                        else np.sign(q)
                        * min(
                            abs(q),
                            0.24 * abs(delta) / (1 / a[i, j] + 1 / a[i, j + 1]) / dt,
                        )
                    )
                    qe[i, j] = q
                    out[i, j if q >= 0 else j + 1] += abs(q)
                if i + 1 < nr and s[i, j] > 0:
                    other = z[i + 1, j] + h[i + 1, j]
                    delta = eta - other
                    depth = max(0.0, max(eta, other) - max(z[i, j], z[i + 1, j]))
                    q = (
                        np.sign(delta)
                        * s[i, j]
                        * dx
                        * depth ** (5 / 3)
                        * np.sqrt(abs(delta) / dx)
                        / ((n[i, j] + n[i + 1, j]) / 2)
                    )
                    q = (
                        0.0
                        if depth < 1e-8 or a[i + 1, j] <= 0
                        else np.sign(q)
                        * min(
                            abs(q),
                            0.24 * abs(delta) / (1 / a[i, j] + 1 / a[i + 1, j]) / dt,
                        )
                    )
                    qs[i, j] = q
                    out[i if q >= 0 else i + 1, j] += abs(q)
                q = b[i, j] * dx * h[i, j] ** (5 / 3) * np.sqrt(h[i, j] / dx) / n[i, j]
                qb[i, j] = q
                out[i, j] += q
        for i in range(nr):
            for j in range(nc):
                scale[i, j] = (
                    min(1.0, v[i, j] / (dt * out[i, j])) if out[i, j] > 0 else 1.0
                )
        for i in range(nr):
            for j in range(nc):
                if j + 1 < nc:
                    q = qe[i, j]
                    dv = q * dt * scale[i, j if q >= 0 else j + 1]
                    v[i, j] -= dv
                    v[i, j + 1] += dv
                if i + 1 < nr:
                    q = qs[i, j]
                    dv = q * dt * scale[i if q >= 0 else i + 1, j]
                    v[i, j] -= dv
                    v[i + 1, j] += dv
                dv = qb[i, j] * dt * scale[i, j]
                v[i, j] -= dv
                ledger[3] += dv
        for i in range(nr):
            for j in range(nc):
                if v[i, j] < -1e-12 or not np.isfinite(v[i, j]):
                    raise ArithmeticError("invalid volume")
                if v[i, j] < 0:
                    v[i, j] = 0.0
        t += dt
        steps += 1
    return ledger, steps


def simulate(
    domain,
    rate=50.0,
    duration=600.0,
    recession=300.0,
    interval=60.0,
    dt=0.25,
    closed=False,
    drain=None,
    storage_capacity=None,
    release=None,
    infiltration_factor=1.0,
    roof=True,
    adaptive=False,
    series=None,
    callback=None,
):
    if (
        not np.isfinite(
            [rate, duration, recession, interval, dt, infiltration_factor]
        ).all()
        or min(rate, recession, infiltration_factor) < 0
        or min(duration, interval, dt) <= 0
    ):
        raise ValueError("invalid forcing")
    if series is None:
        series = [(duration, rate)]
    if not series or any(
        not np.isfinite([length, intensity]).all() or length <= 0 or intensity < 0
        for length, intensity in series
    ):
        raise ValueError("invalid series")
    edges = np.cumsum([item[0] for item in series])
    duration = float(edges[-1])
    for field in (drain, storage_capacity, release):
        if field is not None and (
            field.shape != domain["active"].shape
            or not np.isfinite(field).all()
            or np.any(field < 0)
        ):
            raise ValueError("invalid intervention")
    p = domain
    dx = float(p["cell_size_m"])
    active = p["active"]
    a = np.where(active, p["open_fraction"] * dx**2, 0.0).astype(float)
    z = np.where(active, p["elevation"], 0.0).astype(float)
    n = np.where(active, p["manning_n"], 1.0).astype(float)
    zero = np.zeros_like(a)
    if not active.any():
        raise ValueError("empty domain")
    rain_area = a.copy()
    excluded = np.where(p["valid"], dx**2 - a, 0.0)
    if roof and "catchment" in p:
        rain_area = p["catchment"]
    elif roof:
        # Route blocked and small excluded valid areas to nearest active cell; conceptual runoff assumption.
        eligible = active & p.get("connected", active) & (p["open_fraction"] >= 0.75)
        if not eligible.any():
            eligible = active
        idx = distance_transform_edt(
            ~eligible, return_distances=False, return_indices=True
        )
        np.add.at(rain_area, tuple(idx), excluded)
    rain = rain_area / 3600000
    inf = a * p["infiltration_mm_h"] * infiltration_factor / 3600000
    b = zero if closed else p["boundary_open_fraction"].sum(axis=0).astype(float)
    v = zero.copy()
    st = zero.copy()
    ledger = np.zeros(5)
    frames = [zero.astype("float32")]
    times = [0.0]
    metrics = []
    steps = 0
    t = 0.0
    while t < duration + recession - 1e-8:
        knot = np.searchsorted(edges, t, side="right")
        end = min(t + interval, duration + recession)
        if t < duration:
            end = min(end, float(edges[knot]))
            rate = series[knot][1]
        l, k = advance(
            z,
            a,
            n,
            p["east_open_fraction"].astype(float),
            p["south_open_fraction"].astype(float),
            b,
            rain * rate if t < duration else zero,
            inf,
            zero if drain is None else drain,
            zero if storage_capacity is None else storage_capacity,
            zero if release is None else release,
            end - t,
            dt,
            dx,
            v,
            st,
            adaptive,
        )
        ledger += l
        steps += k
        t = end
        if callback:
            callback(t)
        h = np.divide(v, a, out=zero.copy(), where=a > 0)
        frames.append(h.astype("float32"))
        times.append(t)
        metrics.append(
            dict(
                time_s=t,
                wet_area_m2=float(a[h >= 0.05].sum()),
                max_depth_m=float(h.max()),
                surface_m3=float(v.sum()),
                storage_m3=float(st.sum()),
                rain_m3=float(ledger[0]),
                infiltration_m3=float(ledger[1]),
                drain_m3=float(ledger[2]),
                boundary_m3=float(ledger[3]),
                release_m3=float(ledger[4]),
                residual_m3=float(ledger[0] - ledger[1:].sum() - v.sum() - st.sum()),
            )
        )
    return dict(
        times=np.array(times),
        depth=np.stack(frames),
        metrics=metrics,
        steps=steps,
        area_m2=float(a.sum()),
    )
