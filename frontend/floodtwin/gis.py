from pathlib import Path
import numpy as np, rasterio, json
from rasterio.transform import from_origin

p = np.load("hydraulic_domain_1m.npz")


def write(name, arr, unit):
    file = "results/" + name + ".tif"
    with rasterio.open(
        file,
        "w",
        driver="GTiff",
        width=500,
        height=222,
        count=1,
        transform=from_origin(779681, 3307272, 1, 1),
        crs="EPSG:32643",
        nodata=-9999,
        dtype="float32",
        compress="deflate",
    ) as ds:
        ds.write(np.where(p["active"], arr, -9999).astype("float32"), 1)
        ds.update_tags(
            unit=unit, source="FloodTwin simulation • estimated", threshold_m=0.05
        )
    with rasterio.open(file) as ds:
        assert (
            ds.crs.to_epsg() == 32643
            and ds.bounds.right == 780181
            and ds.bounds.bottom == 3307050
        )


for base, plan in [("base0", "plan7"), ("era0", "era7")]:
    peaks = []
    for name in [base, plan]:
        data = np.load("results/" + name + ".npz")
        h = data["depth"]
        t = data["times"]
        wet = h >= 0.05
        peak = h.max(0)
        peaks.append(peak)
        write(name + "_max_depth_m", peak, "m")
        write(name + "_arrival_s", np.where(wet.any(0), t[wet.argmax(0)], -1), "s")
        write(
            name + "_duration_s",
            np.sum(wet[1:] * np.diff(t)[:, None, None], axis=0),
            "s",
        )
    write(plan + "_minus_" + base, peaks[1] - peaks[0], "m")
