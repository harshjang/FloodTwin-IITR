# Custom rainfall on the public site

Select Custom rainfall, choose the storm and measures, and run the comparison. Keep the tab open. A browser worker computes an independent dry-start baseline and, when selected, a plan on the 1 m grid. The timeline samples every 30 seconds through five minutes of recession. The CSV reports the displayed simulation. Cancel stops the worker. Devices without WebGL2 use a schematic plan view with the same underlying grid.

The steady intensity range is 0–150 mm/h in whole numbers. Two-stage storms use half and one-and-a-half times the mean, limited to a mean of 100 mm/h. Each storm lasts 1–60 minutes. Longer runs can take minutes and use substantial device memory. A modern browser with gzip DecompressionStream is required.

## Rebuild

From this directory with Python, NumPy and Node installed, run the following commands. The first step restores the published assets and checks hashes. Skip it if the original model inputs and generated web assets are already present.

```
python restore_release.py
npm ci
npx esbuild src/app.js --bundle --minify --outfile=web/app.js
python static_build.py
```

Serve the resulting dist directory over HTTP. The original local Python job API remains available in the local build. With the original model data, SciPy and Numba installed, run `node check_browser.cjs` to compare a variable one-minute storm with all measures against Python, check zero rain and check budget enforcement.

The calculation uses diffusive wave routing, adaptive time steps and conservation checks. Soil multipliers, roof routing, inlet capacities and storage release are assumptions. Model agreement does not establish field accuracy. Use for research and scenario comparison only.
