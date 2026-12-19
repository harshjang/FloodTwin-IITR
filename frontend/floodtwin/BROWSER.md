# Custom rainfall on the public site

Select Custom rainfall, choose the storm and measures, and run the comparison. Keep the tab open. A browser worker computes an independent baseline with the same initial conditions and, when selected, a plan on the 1 m grid. The timeline samples every 30 seconds for storms up to one hour, every two minutes through three hours and every five minutes thereafter, with extra samples at rainfall transitions. The default recession is five minutes. The CSV reports the displayed simulation. Cancel stops the worker. Devices without WebGL2 start in plan view and can load software 3D.

The steady intensity range is 0–150 mm/h in whole numbers. Two-stage storms use half and one-and-a-half times the mean, limited to a mean of 100 mm/h. Each storm lasts 1–360 minutes. Longer runs can take tens of minutes or longer and use substantial device memory. A modern browser with gzip DecompressionStream is required.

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

## Research release 4

The public static build includes the new calculation and GIS controls. The original local Python job service remains a reference for the standard parameters. For full browser functionality use the generated dist directory. The old offline HTML and walkthrough predate these changes.

### Demonstration

1. Enable Flow and Rain. Rewind and play a saved storm. Try the Road depths and 1 m contours layers. Water shading uses reconstructed currents and depth. Arrows indicate direction from sampled Manning gradients across open faces. Their spacing, speed and the projected rain streaks are illustrative. They cannot determine local velocity or travel safety.
2. Select Custom rainfall and expand Rainfall data & drainage. Start with a one-minute storm at 60 mm/h. Enable inlets and the pipe limit. Run comparison. For custom runs, orange rings in Flow indicate water removed in the last output interval. The CSV includes cumulative volume per unblocked inlet, indexed by its row-major cell number.
3. The optional discharge ceiling takes the smallest of inlet capacity, full circular pipe Manning flow and a head-dependent orifice flow, then applies blockage and available water. Each hypothetical pipe drains off-site independently. Diameter is in mm, slope in parts per thousand, Manning n is 0.013 and the orifice coefficient is 0.62. No connected network, tailwater or groundwater is inferred. Boundary outflow scales surface escape only. Optional infiltration capacity scales by 0.25 + 0.75 exp(−F/15 mm), where F is cumulative infiltration depth. This sensitivity assumption has no measured calibration. Initial water applies uniformly over active cells.
4. Upload CSV with increasing end minutes and rates, for example two lines of 1,45 and 2,15. Entries represent piecewise constant intervals. The optional Open-Meteo request uses hourly rain for the next six full UTC hours at a fixed campus location. See https://open-meteo.com/en/docs for source and licence. A forecast is an input scenario. Restoring saved settings does not refresh forecasts.
5. Compare maps uses independent sampled maximum depths. Ranked clusters use four-neighbour connectivity across all cells ever reaching 5 cm. Road patches require at least half road coverage. Building screening uses active cell centres within 2 m outside estimated footprints. Inspect the selected cell history, trace a terrain profile or highlight the static D4 upstream area. These topographic paths are independent of dynamic flood routing. Grid check explains the short-pulse resolution sensitivity.
6. Export peak depth in metres as EPSG 32643 GeoTIFF, or representative points and intervention centres as WGS84 GeoJSON. Values in the depth raster are rounded to 0.1 mm. The time-series ledger uses full numerical precision. Print map comparisons and results separately. Projects can be ranked by user-entered unit costs within the computed options. Suggested inlet coordinates screen wet, eligible cells near cluster maxima within the credit limit. Confirm outlets and run a new plan before drawing conclusions.

### Verification

Run the following after the static build from the project directory. The spatial test requires restored web assets. The numerical test requires original model inputs and Python dependencies.

```
mkdir -p results
npx esbuild check_spatial.mjs --bundle --platform=node --outfile=check_tmp.cjs
node check_tmp.cjs
node check_browser.cjs
```

The included indices in src/rings.json and src/drainage.json are derived from the original footprints and D4 grid. Rebuild when changing geometry using building_rings.py and routing_index.py with Shapely 2, PyProj, Rasterio and NumPy plus the original geospatial outputs.

## Workspace update 4.1

Open Scenario to choose a replay or simulate a storm. Expand Drainage, soil & rainfall data for the optional pipe and weather controls. The displayed storm and measures are identified above the chart. Settings edited since the last completed run have a warning. Select a point on the chart to move to the nearest sample. Space starts and pauses playback, and the left and right arrows change samples when focus is outside a form control. Use Fit to restore the campus extent. On small screens, Controls opens the sidebar.

The 2D view uses the north-up JPEG already embedded in the original GLB. The build extracts it unchanged. Hatching marks pixels beyond the higher-confidence photo interior. Use Layers to toggle the image and adjust classified overlay opacity. The default 2D view highlights cells reaching 5 cm at the displayed time. All depths includes shallow layers down to 1 mm. Maps use 0.1 mm rounding while summary metrics use solver precision.

Use Analysis for ranked exposure, point history, comparison maps, estimates and grid sensitivity. In Check field observations download the template, then import a CSV for the displayed storm. Use unquoted numeric columns easting,northing,minute,depth_cm in that exact order. Enter WGS84 UTM 43N positions in metres and elapsed decimal minutes from scenario start. Use measured water above local ground in centimetres. Files stay on this device. Samples outside the active domain or time range are rejected. Matching uses the containing 1 m cell and the nearest saved frame, choosing the earlier frame on ties. Positive bias means the model estimates greater depth. Review timing offsets and the matched CSV before interpreting errors. A new simulation clears the comparison.

Run `node check_observations.mjs` with Node 22. Synthetic unit checks do not establish field accuracy. A matched local storm, measured depths and surveyed drainage geometry are still needed for calibration.

## Workspace update 4.2

After choosing a plan, select Change vs baseline. Orange shows higher peak water and teal shows lower peak water. The view suppresses differences below 1 mm. The signed GeoTIFF stores each cell’s sampled maximum minus its baseline maximum in metres, including smaller changes. Peaks can occur at different times. This differs from comparing two frames at a fixed minute.

On devices without WebGL2 choose 3D to load terrain and buildings from the campus GLB. Software rendering caches visible grid cells between camera changes. In version 4.2 this omitted vegetation and water shader effects. Use 2D on slower devices.

For a custom baseline without measures, import observations from at least four occupied 25 m blocks. Test infiltration compares 0.5×, 1× and 1.5×, reserving every fourth occupied block in grid order with all its timestamps. The lowest training RMSE selects a multiplier. Compare its held-out RMSE with the original and save the report. The test leaves the displayed run unchanged. A spatial check within one storm cannot establish accuracy on another storm.

After building, run node check_browser.cjs and node check_observations.mjs. Bundle check_cpu.mjs and check_spatial.mjs individually with esbuild --bundle --platform=node --outfile=check_tmp.cjs and run node check_tmp.cjs after each build.

## Workspace update 4.3

In the public build choose Custom rainfall and expand Drainage, soil & rainfall data. Replays preserve their original forcing and five-minute recovery. The additional options apply to new browser runs. The same soil and edge conditions apply to both halves of a comparison.

- After rain extends the simulation by 5, 15, 30 or 60 minutes. After the first five minutes, output is saved every two minutes or at the coarser long-storm cadence, plus the endpoint. Analysis reports the first saved time at or after rain end from which area at least 5 cm deep stays below or equal to 10% of peak through the final sample. No extrapolation is applied.
- Tailwater is a uniform external depth relative to each local edge, in millimetres. Boundary discharge uses the square root of the positive local depth difference with the original Manning conveyance. It cannot import water. This approximates resistance at open edges, without resolving a receiving channel.
- The optional shared outlet limits total proposed inlet discharge in L/s. Each step computes individual requests after infiltration, including any pipe, clogging and head limits, then scales all requests by the same fraction to fit the combined limit. A limit of zero closes the inlets. Storage release and open edges remain separate. This assumes no travel delay or pipe storage. It cannot resolve surcharge.
- Green-Ampt is a simplified wetting-front option. The soil-adjusted map serves as effective saturated conductivity K. A is suction head times moisture deficit, with an illustrative 20 mm default. For cumulative infiltrated depth F, the potential increment x solves x = K dt (1 + A / (F + x/2)). Actual infiltration is limited by supply and only that amount increments F. This midpoint approximation omits ponded pressure, within-event soil recovery, groundwater exchange and lateral seepage. Declining and constant options remain available. No site parameters were fitted.
- Choose Water surface to see depth-dependent colour and playback interpolation. WebGL uses actual terrain geometry, building shadows, rain ripples and an approximate reflection based on ray samples against the model roof elevations. The reflections and illustrative sun do not affect the physics. Software mode projects original mesh materials with optional Trees under Layers. It shades depth on the ground without vertical displacement. For numerical comparisons use the classified layers and saved sample values.

Tests include a closed-form budget check on the shared outlet, extended recession, invalid inputs, a dry case, signed raster round trips, building occlusion, roof shading, and agreement with Python for the original variable storm. These tests address implementation behaviour. Site accuracy and the quality of inferred parameters remain unverified.

## Workspace update 4.4

Select Custom rainfall → Groundwater & underground pipes. Both options start off. Enabling routing selects the stormwater inlets. With custom positions include at least one inlet. Run Simulate, then open Analysis to select a layer, read balances and export the displayed sample. Tests use node check_subsurface.cjs after building. Inputs and geometry are scenario assumptions only.

**Groundwater.** Each active cell has a 3 m thick unconfined storage layer. Specific yield converts stored volume to head. Initial depth is uniform below local grade. Soil uptake fills available pore space directly, without unsaturated travel time. Optional external recharge runs through recession. About every five seconds and at reporting boundaries the model transfers groundwater across open adjacent cells using head differences and an assumed transmissivity of 0.00002 m²/s. Flux limits bound donor withdrawal and head equalization. Closed edges and the surface connectivity mask are simplifications. Where local infiltration capacity is positive and groundwater head exceeds surface water level, the excess returns to the surface until heads match. The water table map rounds depth below grade to 2 cm and clips artesian heads to zero. Saturated area uses unrounded heads. External recharge and initial depth must be justified independently for real storms.

**Pipe routing.** Proposed inlets with positive capacity connect to a single junction at the lowest active inlet. Straight-line lengths have a 5 m minimum. The map draws a schematic overlay at illustrative depth, without verifying cover, building crossings or actual connectivity. Branch storage equals length times circular area. Available intake respects the existing head, pipe, blockage and optional shared limits plus remaining volume. Each branch drains as a linear reservoir with residence time equal to its capacity divided by Manning full discharge. Junction filling reduces transfer by the square root of free volume fraction with a minimum multiplier of 0.1. The outfall removes water up to the selected L/s, and excess above junction capacity spills into the surface cell. This simple routing approximation omits pressure waves, reverse branch flow, groundwater leakage through pipe walls and real sewer topology. The outfall setting is independent of surface tailwater.

**Accounting.** When coupled, infiltration and captured drain volume are internal transfers. Net groundwater storage change equals infiltration plus external recharge minus seepage. Captured drainage equals remaining pipe and junction water plus cumulative outfall and surcharge. CSV reports these terms separately. The baseline uses the same groundwater settings without the proposed pipes. The water table GeoTIFF uses metres below ground in EPSG:32643. Pipe GeoJSON uses longitude and latitude with a hypothetical flag and model lengths. The hub branch is a point. The dark trace in Water surface fades over five simulated minutes after a sampled wet frame. It is a visual cue only.

## Workspace update 4.5

Select **Compare drainage scenarios** in Scenario. The chart shows four fixed simulations at 30-second intervals. Pick a metric and time. Select a row and choose Map to replay the corresponding hydraulic fields without running the solver again. The selected run becomes editable in Custom rainfall. Restore previous setup returns to the previous controls. An edited run no longer has a matched counterpart after recalculation.

All runs start with 20 mm of surface water, receive 140 mm/h for 60 seconds, and continue through 300 seconds of recovery. The assumed groundwater depth starts at 100 or 1 cm and the outfall limit is 15 or 0 L/s. Each run uses Green-Ampt uptake, specific yield 15%, external recharge 10 mm/h throughout, eight proposed inlets, 150 mm pipes, slope 5 per thousand, and junction volume 1 m³. A separate no-inlet control uses the matching groundwater setting. None of these parameters represents a surveyed pipe network or observed event.

Exposure in m²·min is the trapezoidal time integral of area at least 5 cm deep including the initial state. Spill is the total volume returned from the junction to one surface cell. Depth spikes in that cell depend on the assumed overflow location and grid resolution. The CSV contains 12 post-start samples per case. The existing peak comparison is relative to the no-inlet control. The new Blocked − open depth layer instead subtracts simultaneous saved depths within a fixed groundwater pair. Find largest change searches every sample for the largest absolute difference and preserves its sign in the readout. The layer hides changes below 1 mm while Δ GeoTIFF stores every quantised difference in metres in EPSG:32643.

Build using the existing static build instructions with Node 22.12+ and Python. The added build_comparison.cjs step runs the public worker model with two concurrent processes. It checks control agreement and mass balance, then writes dist/cases.json and four compressed case files. To regenerate only these assets after the domain has been exported run node build_comparison.cjs. Run node check_comparison.mjs for the exposure, CSV, archive, paired signs and GIS checks. Generated replay data is built from source and excluded from the source commit.

## Workspace update 4.6

This release supersedes the single-cell spill and branch assumptions in 4.4 and 4.5. See web/guide.html for the illustrated methods, limits and experiment. Use #spill to open the shallow blocked-outlet example, #compare to explore the paired cases and #tour for the introductory tour.

Circular branches store intercepted water. The slope drop and local water depth drive transfer against junction pressure. A nominal 0.5 m² shaft holds excess volume above the rim. Return is limited by available head, aperture, receiver level and stored water, partitioned across the hub and hydraulically connected face neighbours. Junction volume already includes excess storage. The outfall is a capped sink. These are hypothetical connections, with no pipe momentum solver or surveyed network.

New browser runs pack net face transfers into display vectors. stream.js traces short paths through connected wet cells. The shader and projected cues use interval mean spill rates. Peak rates, first onset, head and per-cell cumulative volumes appear in individual CSV exports. The paired CSV includes interval rate and head. Hardware acceleration enables the water shader. Software 3D uses ground shading.

After building the app and static data run node check_subsurface.cjs, node check_comparison.mjs and node check_flow.mjs. The comparison build writes v46-cases.json and v46-case0.dat through v46-case3.dat. Each gzip archive contains two uint16 depth stacks followed by byte water-table and byte flow stacks. Rebuild these together whenever the worker or domain changes.

## Version 5.0

Use #lab for matched outlet maps, an eight-corner uncertainty experiment and numerical checks. Use #wave for the dynamic-wave higher-intake replay. The existing #spill example still uses storage routing.

The custom worker accepts independent momentum and dynamic flags. Dynamic requires a network. Routing uses 1D Saint-Venant finite volumes on area-equivalent box branches with a pressure slot, stage exchange with a single junction and subcycling. Local inertia is a reduced momentum approximation. See web/guide.html#waves for equations, numerical assumptions, scenario values, sources and limitations. Signed branch_ID_ls reports interval mean net delivery in L/s, while backflow_m3 accumulates gross internal reversals. Branch markers show interval direction. Projected links are schematic.

After bundling the client and rebuilding the domain, static_build.py invokes the comparison builder, check_waves.cjs, build_waves.cjs, build_stress.cjs and check_lab.mjs in order. The wave builder runs up to four Node processes. Retain v46 archives as controls. Run node check_subsurface.cjs, node check_comparison.mjs and node check_flow.mjs for regression coverage. The three map archives and sensitivity outputs must be regenerated whenever the grid, settings or worker change. See src/lab.js for plots and CSV construction.
