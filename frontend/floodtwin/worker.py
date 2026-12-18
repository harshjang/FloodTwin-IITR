import sys, json
from model import run

key, cfg = sys.argv[1], json.loads(sys.argv[2])
duration = cfg.pop("minutes") * 60
cfg["depth"] /= 100
mask = cfg.pop("mask")
for m in [0, mask] if mask else [0]:
    run(key + str(m), duration=duration, mask=m, progress=key, **cfg)
