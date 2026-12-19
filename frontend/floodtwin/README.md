# FloodTwin IIT Roorkee

[Open the public 3D replay](https://floodtwin-iitr.jokher-9372.chatgpt.site)

This directory contains the source of the campus replay, local storm solver and validation tools. The public site hosts ten saved scenarios. A local Python process handles custom storms. The hosted site is a published snapshot. Merging code here does not trigger a deployment.

## Build the replay

Run from frontend/floodtwin with Python 3.12 and Node.js with npm. Create and activate a virtual environment first.

    python -m pip install -r requirements.txt
    python restore_release.py
    npm ci
    npx esbuild src/app.js --bundle --minify --outfile=web/app.js
    python static_build.py
    python -m http.server 8183 --bind 127.0.0.1 --directory dist

Visit http://127.0.0.1:8183/ in a WebGL 2 browser. Alternatively run python bundle.py and open web/OPEN.html to replay offline. The original model and cached results stay out of Git. The restore script verifies SHA-256 for each published chunk and each reconstructed file against release.json. If the live snapshot changes, pass the directory of the matching static export to python restore_release.py instead of using the network. Keep archival copies outside Git.

## Local solver and tests

After restoring the viewer, install the additional spatial dependencies and regenerate input grids. This overwrites generated inputs and the baseline simulation in the local checkout.

    python -m pip install -r geospatial/requirements.txt
    python rebuild_domain.py
    python independent.py
    python launch.py

The loopback-only server opens the browser automatically. Do not expose the custom worker on a public interface. For a spatial comparison after rebuilding, run python model.py check1m check05m fine followed by python -m diagnostics.grid. Run python -m diagnostics.study coarse to repeat the short pulse at a fixed step. The test_release.py browser smoke test requires Playwright, Chromium, the built dist directory and the offline bundle.

## Sources and validation

Terrain comes from the project-supplied campus GLB, EPSG:32643. Origin is 779681 E, 3307272 N and 211 m in the unverified source datum. Grid columns increase east and rows increase south. Terrain, buildings and links are estimates without field calibration. The 60 mm/h storm is hypothetical. The 9.2 mm/h replay uses [Open-Meteo ERA5](https://open-meteo.com/en/docs/historical-weather-api) precipitation from 10 July 2026, 20–21 UTC, applied uniformly to initially dry ground. This regional reanalysis cannot establish campus-scale observed depths.

At a 5 cm threshold, the 15-minute test showed a 0.38% difference in peak area between 1 m and 0.5 m grids. Matched-time spatial overlap was 67.24%. The one-minute pulse failed the spatial check, with 13.57% overlap. See GRID_CHECK.md for controlled comparisons. Survey markers are proposed check locations only. Intervention capacities, releases, infiltration and cost credits are illustrative. Use for educational comparisons only. This project does not provide flood warnings, safe routes or construction recommendations.
