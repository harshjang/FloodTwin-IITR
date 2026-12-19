import json, numpy as np
from pathlib import Path


def summary(n):
    return json.loads(Path("web/" + n + ".json").read_text())["summary"]


def compare(c, f):
    a, b = summary(c), summary(f)
    diffs = {k: 100 * (b[k] / a[k] - 1) for k in ["peak", "volume", "maximum"]}
    h = np.load("results/" + c + ".npz")["depth"]
    g = np.load("results/" + f + ".npz")["depth"]
    p = np.load("hydraulic_domain_1m.npz")
    q = np.load("hydraulic_domain_05m.npz")
    area = p["active"] * p["open_fraction"]
    fine = q["active"] * q["open_fraction"] * 0.25
    wet = (h >= 0.05) * area
    k = wet.sum((1, 2)).argmax()
    A = wet[k]
    B = ((g[k] >= 0.05) * fine).reshape(222, 2, 500, 2).sum((1, 3))
    diffs["coarse_peak_index"] = int(k)
    diffs["fractional_overlap_at_coarse_peak"] = float(
        np.minimum(A, B).sum() / np.maximum(A, B).sum()
    )
    diffs["within_10_percent_area_and_volume"] = (
        max(abs(diffs[x]) for x in ["peak", "volume"]) <= 10
    )
    return diffs


report = dict(short=compare("check1m", "check05m"), long=compare("base0", "fine"))
for a, b in [("base0", "plan7"), ("era0", "era7")]:
    report[b + "_area_change_pct"] = 100 * (summary(b)["peak"] / summary(a)["peak"] - 1)
print(report)
Path("results/comparison.json").write_text(json.dumps(report, indent=2))
