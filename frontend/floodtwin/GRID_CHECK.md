# Grid check • release 3.1

Open Grid check in the header. This comparison uses two fixed baseline scenarios independent of the currently displayed run. Select a storm and click a numbered survey target or use the list. Export all 16 proposed targets with All points. The profiles of the 59 buildings and the original terrain mesh have not been edited.

## Short pulse diagnostics

For 60 seconds of 60 mm/h rain and 30 seconds of recession, each run starts dry and reports every five seconds. Results are maxima across those samples. The threshold stays fixed at 50 mm across all comparisons.

| Experiment | Grid size | Step | Peak wet area m² | Peak volume m³ |
|---|---:|---:|---:|---:|
| Baseline | 1 m | 0.25 s | 13.625 | 103.286 |
| Baseline | 0.5 m | 0.25 s | 36.605 | 103.269 |
| Smaller time step | 1 m | 0.125 s | 13.625 | 103.287 |
| Smaller time step | 0.5 m | 0.125 s | 37.355 | 103.269 |
| Fine rainfall weights aggregated to coarse cells | 1 m | 0.25 s | 14.250 | 103.273 |
| Fine grid assigned coarse bed heights | 0.5 m | 0.25 s | 7.867 | 103.270 |

The short test fails the project's 10% wet-area tolerance. In the rainfall-weight test, inactive parents pass their input to the nearest active coarse cell. In the bed test each 2 × 2 group receives the corresponding coarse elevation where available. This creates artificial steps. It demonstrates sensitivity to local terrain representation and does not identify a correct grid. Neither diagnostic changes production inputs. Recheck local grades, curbs, entrances and runoff paths before considering terrain edits. No parameter was adjusted to force agreement.

## Reading the map

The map uses the coarse run's peak time, not separate peak times. At 90 seconds the two extents are 13.625 and 36.605 m². At 18 minutes in the longer event, the extents are 9,378.813 and 9,411.910 m². The fine run's own maximum is 9,414.332 m². The weighted overlap is sum(min(A,B)) / sum(max(A,B)) using wet areas in matched 1 m squares. This allows for partial openings but cannot resolve locations inside a square. The display shows any wet fraction. Use the exported rasters for quantitative comparisons.

The two diagnostics/*_extent.tif files contain coarse wet area, fine wet area aggregated by summation and fine minus coarse in m². Positive values indicate more inundation in the fine run. CRS is EPSG:32643. The GeoJSON uses longitude/latitude, WGS84. In survey.csv, E_m and N_m use EPSG:32643. Fine mean depth is weighted by active ground area. Never use the modelled depth fields as observations.

## Survey priority

Within each event, candidate cells must be in the source photo interior, outlet connected at 1 m, at least 75% open at 1 m and active at both scales. Rank by summed absolute wet-area differences across the surrounding 5 × 5 m neighbourhood. Keep sites at least 15 m apart within each event. Event sets can overlap. P means pulse, S means 15-minute storm. Put a survey point on accessible ground and document any offset. Record UTC, survey height and datum, inlet condition, photo ID, notes and measured depth when available. Leave unavailable entries empty. The 16 targets are model-selected and do not constitute an independent validation set.

