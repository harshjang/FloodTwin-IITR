# FloodTwin IITR — Implementation Proposal

## 1. Problem Statement
During heavy monsoon rainfall, low-lying stretches and intersections across the IIT Roorkee campus (such as the Main Road / MAC / Bhawan corridors) experience recurring waterlogging that disrupts pedestrian and cycle movement. Existing static maps do not let planners or students interactively visualize where runoff accumulates or test how targeted drainage interventions mitigate flooding.

## 2. Intended Approach
Build a lightweight, interactive browser-based 3D Digital Twin of a flood-prone IIT Roorkee campus zone:
- **3D Campus Reconstruction:** Extract real building footprints, road networks, and land-use polygons for a focused IITR zone and extrude them into a 3D scene with relative elevation differences (raised roads vs. low-lying depressions).
- **Dynamic Runoff & Waterlogging Simulation:** Implement a grid-based surface water accumulation model controlled by an interactive **Rainfall Intensity** slider (Light to Heavy Monsoon), visually highlighting inundated road segments by depth.
- **Drainage Intervention Sandbox:** Provide toggleable mitigation options (e.g., additional storm drains, permeable pavement, retention bioswales) constrained by a simulated budget so users can compare before-and-after flooded area metrics.

## 3. Data & Tools Needed
- **Spatial Data:** [OpenStreetMap](https://www.openstreetmap.org/) and [Overpass Turbo](https://overpass-turbo.eu/) (GeoJSON exports of IITR building footprints, roads, and drainage features) plus open DEM/elevation data for relative terrain relief.
- **3D & Web Stack:** JavaScript/React with **Three.js** (or WebGL) for 3D rendering, orbit/pan/zoom camera controls, and an interactive HUD dashboard.
- **Deployment:** GitHub Pages or Vercel for live browser access.

## 4. Validation Plan
- **Spatial Alignment Check:** Cross-verify exported GeoJSON footprints and road widths against satellite imagery of the selected IITR zone to ensure accurate scale and CRS alignment.
- **Hydrological Sanity Testing:** Verify mass conservation and flow direction across low-elevation sinks under zero-rain, moderate-rain, and extreme-monsoon scenarios, ensuring drainage upgrades measurably reduce peak water depth and flooded surface percentage.

## 5. Expected Output
- A deployed, interactive 3D web visualization of the selected IITR campus zone with real-time rainfall controls, toggleable drainage upgrades, and live metrics (**Flooded Area %** and **Budget Used**).
- Clean, documented source code and a short walkthrough demo demonstrating baseline flooding vs. post-intervention results.