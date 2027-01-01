# FloodTwin IITR · 3D scene explorer

Explore a synthetic campus and compare water depths at three points in time. The viewer runs in the browser with React and Three.js. It uses bundled examples and needs no backend, credentials or external map service.

**All geometry and depths are invented.** The examples demonstrate how the viewer displays data. They cannot establish rainfall response, drainage effectiveness, flood risk or safe routes.

## Run locally

Use Node.js 22.12 or later, npm and a WebGL 2 browser. From the repository root in PowerShell, run:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open the local URL printed by Vite. If the scene fails to start, choose **Retry 3D view**. If it still fails, check browser hardware acceleration and WebGL 2 support, then reload. Use Ctrl+C to stop the server.

If the browser temporarily loses its WebGL context, playback pauses. When graphics recover, the viewer redraws the same frame with the selected cell and scenario. Press **Play** to continue.

## Demo walkthrough

1. Choose **Top view**. In **Scene layers**, lower building opacity to see the paths, then choose **Reset layers**. This restores visibility and opacity without moving the camera.
2. Select **Building 4** from **Inspect a building**. Its centre is 138 m east and 147 m north of the southwest corner. The ground elevation is 7 m above the synthetic datum. Press Escape to clear the selection.
3. Choose **Flood depth**, then **Cell values**. Each square covers 5 × 5 m. Zero means dry. A dash indicates a missing value. Areas outside the grid have no readings.
4. Choose **Compare A & B** and **Replay**. The timeline advances from 0 to 15 to 30 minutes at 1.5 seconds per step. Pause or use the slider to inspect a frame. Switching examples preserves the selected minute.
5. Select **Depth difference (B − A)** from the scenario menu. Teal cells are shallower in B and orange cells are deeper. With **Cell values** on, zero means equal depths, even when both cells are wet. A dash means either reading is missing.
6. At 30 minutes, check the comparison against the table below. Switch between **3D view** and **Top view** to see the same patch from different angles. **Reset view** returns to the overhead grid without changing the time or selected cell. Choose **Flood depth** again to return to the campus overview.

| Synthetic example | Wet area | Maximum depth | Area with readings |
| --- | ---: | ---: | ---: |
| A | 525 m² | 35 cm | 775 m² |
| B | 350 m² | 19 cm | 775 m² |

Tap a grid cell or use **Inspect cell** to follow its reading during playback. Columns A–H run west to east and rows 1–4 run north to south. At 30 minutes, E3 reads 35 cm in A and 8 cm in B, a difference of −27 cm. Press Escape to clear the selection.

Choose **History** for the selected cell to pause playback and compare A, B and their difference at every available time. The highlighted row marks the current frame. Close the table to return to the same cell.

Depth labels show up to one decimal place in centimetres. If a nonzero magnitude would round to zero, the label shows `<0.1` with a leading sign for differences. Colours and wet areas use the original readings.

The comparison uses only cells with readings in both examples. Each cell with positive depth contributes 25 m² to wet area. The bars use the full 800 m² patch as their denominator. At 30 minutes, B has 175 m² less wet area than A across the 775 m² with shared readings. Neither example represents a specific drainage intervention.

Both flood camera presets draw the grid over the trees. At lower viewing angles, nearby objects can obscure cells. Use **Top view** to read the whole grid.

Drag to orbit, right-drag to pan and scroll to zoom. On touchscreens, use one finger to orbit, two to pan and pinch to zoom. With the canvas focused, use arrow keys to pan. Tab reaches the camera buttons and layer controls. **Cell values** also exposes the readings as a table to screen readers.

## Coordinate and depth conventions

- [Site plan](src/site.json) — 290 × 190 m, 14 buildings and seven roads. Rows contain centre east, centre north, width and depth in metres, followed by wall height for buildings. The first road is the east–west avenue.
- [Coordinate conversion](src/geometry.js) — the southwest origin maps to the centred scene using `(east - width/2, elevation, depth/2 - north)`. One scene unit is one metre.
- [Terrain](src/fixture.js) — synthetic terraces span 0–12 m at 1 m mesh spacing. There is no geographic CRS or surveyed vertical datum. Roads sit 0.28 m above the surface for display.
- [Depth examples](src/flood/examples.json) — two hand-written sequences on an 8 × 4 grid starting 200 m east and 85 m north. Columns run west to east and rows south to north. Depths are metres above local ground, with `null` for missing readings.
- [Overlay](src/flood/overlay.js) — the grid follows terrain with a fixed 0.4 m drawing offset above the ground. Colour and centimetre labels encode depth. The 10 and 20 cm colour boundaries are display choices.

## External data

The [example loader](src/flood/loadExamples.js) accepts synthetic fixtures only. Its format is internal to the viewer.

- [Terrain workstream](https://github.com/harshjang/FloodTwin-IITR/pull/11#issuecomment-8070648988) — GeoTIFF and GeoPackage outputs are planned. Confirm the study boundary, projected CRS, resolution, cell alignment, vertical datum, units and missing values before importing them.
- [Simulation workstream](https://github.com/harshjang/FloodTwin-IITR/pull/6) — agree on the terrain reference, depth versus water-surface elevation, units, time and scenario identifiers, missing values and a sample payload before implementing an adapter.

Follow the [dataset requirements](../data/README.md) for source, licence, coverage, transformations and limitations. Keep restricted inputs outside Git.

## Verification and static hosting

Run these commands from `frontend/`.

| Command | Purpose |
| --- | --- |
| `npm.cmd test` | Check geometry, terrain alignment, fixture validation and depth summaries. |
| `npm.cmd run test:browser` | Build and exercise playback, controls, resizing, accessibility and simulated WebGL context loss in an installed Microsoft Edge browser. |
| `npm.cmd run build` | Generate static files in `dist/` with relative asset paths. |
| `npm.cmd run preview` | Serve the existing build locally for manual inspection. |

For static hosting, use `frontend` as the working directory, run `npm ci` and `npm run build`, and serve the contents of `dist/` over HTTPS. Keep the generated asset directory alongside `index.html`. Use the trailing slash on a subfolder URL. After publishing, reload that URL and check the 3D scene and **Flood depth** view.
