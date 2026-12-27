# Frontend

The [15 December planning review](https://github.com/harshjang/FloodTwin-IITR/pull/10#pullrequestreview-6344538611) assigns this workstream the browser scene, camera, layers and display of supplied results. [PR #6](https://github.com/harshjang/FloodTwin-IITR/pull/6) owns the initial surface-water accumulation and drainage prototype.

## First local preview

From `frontend/`, run `npm.cmd ci` to reproduce the installation and `npm.cmd run dev` to start Vite. Open the printed URL in a WebGL 2 browser. This local prototype uses React and Three.js. The 290 × 190 m fixture uses a centred origin with +X east, +Y up and −Z north. It has no geographic reference.

Run `npm.cmd test` for fixture checks and `npm.cmd run build` for the production build. With Vite on port 5173 and Microsoft Edge installed, run `node tests/browser.js` for browser checks.

The following are proposed acceptance criteria for the prototype. The scene starts with a deterministic synthetic layout. Keep a visible **Synthetic example** label throughout navigation. Use generic shapes without real campus names, coordinates or flood values.

1. Open the preview and see the whole example area. Show loading progress or a clear error if the scene cannot start.
2. Orbit, pan and zoom using a mouse or touch. Provide keyboard-accessible controls and a reset action that restores the opening view.
3. As terrain, buildings and roads are introduced, allow each layer to be hidden independently. Keep the camera position unchanged and show the active layers and units.

Use labelled controls with visible keyboard focus. Communicate layer state with text or checkboxes as well as colour. Keep the scene and controls usable on narrow screens. Explain how to recover if the browser cannot initialise 3D rendering.

## Data and integration

`src/site.json` is an invented rectangular plan for this preview. Coordinates start at the southwest corner. Building rows contain centre east, centre north, width, depth and wall height in metres. Road rows omit height. The first road is the marked east-west avenue. Trees are generated separately for this layout.

`src/geometry.js` checks units and footprint bounds before rendering. It maps east, north and elevation to scene coordinates `(east - width/2, elevation, depth/2 - north)`. The inspector reverses that conversion. One scene unit represents one metre. This format is internal to the preview.

The synthetic surface uses an arbitrary zero with no geographic CRS or vertical datum. Smooth ramps in `src/fixture.js` create 0–12 m terraces tailored to these building footprints. The terrain mesh samples them at 1 m spacing. Buildings and trees use the same function at their centres. Roads follow the surface with a 0.28 m visual offset. Colours show ground elevation only. All heights are invented for rendering tests.

The first preview reads local fixtures and requires no remote API or credentials. Document the fixture origin, axis directions and units alongside the geometry. Keep coordinate conversion separate from rendering. Confirm a single study boundary with maintainers before using campus inputs and follow the [data requirements](../data/README.md).

No simulation schema has been agreed. Before connecting results, coordinate with the PR #6 contributor on spatial alignment, units, time and scenario identifiers, missing values, provenance and limitations. Record the agreement and a sample payload before implementing an adapter. Report incompatible data explicitly. Missing results must never appear as zero flood depth.

Distinguish synthetic fixtures, sourced geometry, assumed geometry and simulated results in the interface. Do not present outputs as calibrated depths or operational forecasts.

### Synthetic depth examples

`src/flood/examples.json` contains two hand-written examples for testing the viewer at 0, 15 and 30 elapsed minutes. Neither represents rainfall, drainage effectiveness or a model run.

Choose **Flood depth** to focus on example A at 30 minutes. Click again to hide the grid and return to the opening camera. **3D view** and **Top view** keep the grid visible for context. Labels show centimetres rounded to the nearest whole number. Blue bands separate positive depths up to 10 cm, above 10 through 20 cm and above 20 cm. They are display categories only. A cream zero means dry and a grey dash means missing. The grid follows the terrain with a fixed 0.4 m drawing offset to clear road markings. Its position does not encode water height.

The grid covers a 40 × 20 m patch across the synthetic avenue. Its southwest corner lies 200 m east and 85 m north of the site origin. Each row runs west to east through eight 5 m cells. Rows progress northwards. Values are depth in metres above local ground. Zero means dry. A null cell or an area outside the patch has no reading.

`src/flood/loadExamples.js` validates the examples and maps cell centres into scene space. Frame indices match the returned cell order. Keep the synthetic label visible when displaying these examples.

Before importing external results, confirm the following with the contributors.

- **Terrain (#11)** — study boundary, projected CRS, grid origin and orientation, pixel centres or edges, resolution, elevation units, datum, missing values and licence.
- **Simulation (#6)** — matching terrain reference, depth versus water-surface elevation, units, scenario IDs, time reference, missing values and a sample output for alignment tests.

## Validation and deployment

Each layer has a visibility switch and an opacity slider (10–100%). Hiding a layer retains its opacity. **Reset layers** restores full visibility and opacity without moving the camera. Translucent buildings and trees stop casting shadows to reveal the ground. The elevation legend represents the original colours at full opacity.

Use **Top view** to inspect the synthetic pedestrian layout. **Paths** shows entrance walks and courtyard connections. **Roads** includes the three painted crossings. Paths are 2.4 m wide and follow the synthetic surface. Their bends and tree positions are specific to this fixture. They provide no evidence of real access or evacuation routes.

- Reload the fixture and compare object counts, coordinates and initial camera framing. Check known distances and shared landmarks across layers.
- Exercise navigation and reset with pointer and keyboard. Toggle each available layer twice and verify that other layers stay unchanged.
- Check narrow and desktop layouts, loading failures and unavailable 3D rendering. Record browser, device, viewport, fixture size, load time and frame rate during navigation.

Start with a local browser preview. Hosting, supported browsers, performance targets and the frontend stack remain open. Record proposed architecture decisions using the [decision template](../docs/decisions/0000-template.md) before treating them as approved. Only publish cleared assets and data.
