# General
Building visuals to present various municipal data points.
Use `uv` as a package manger:
    - `uv run`
    - `uv add`
    - `uv sync`

# Data
Connect to /home/bnoffke/stmsn_dbt/target/stmsn-prod.duckdb
`load spatial;`

The db file is catalog-only (views over `gs://stmsn-*` parquet) — no baked-in credentials. Any script touching `fact_*` tables must also register GCS creds per-session:
```sql
INSTALL httpfs; LOAD httpfs;
CREATE OR REPLACE SECRET gcs_secret (TYPE GCS, KEY_ID '<GCS_KEY env var>', SECRET '<GCS_SECRET env var>');
```
(see `/home/bnoffke/.local/bin/duckquery` for the reference pattern — it's a quick CLI for ad hoc `DESCRIBE`/schema lookups against this same data. Note `duckquery` does not `LOAD spatial;` itself, so queries touching `GEOMETRY`-typed columns like `fact_alder_districts.geom`/`geom_4326` will fail with a binder error there — run those via `duckdb` directly with `-cmd "LOAD spatial;"` instead.)

Common sources (all grained at entity/year):
    - `fact_parcels`: Each taxable parcel
    - `fact_sites`: Parcels grouped by their shape, useful for granular maps
    - `fact_area_plans`: Summary data on areas of the city
    - `fact_alder_districts`: Summary data grouped by alder districts
    - `fact_tax_roll`: Consolidated history of tax rolls by parcel

Common join keys:
    - `parcel_id`: The parcel's ID
    - `*_year`: Some sort of year designation, history varies (tax roll extensive, everything else limited recent snapshots)

Feel free to document schemas locally with an md file for efficient look-up.

# Visual preferences
## Maps
`pydeck` is the preferred mapping tool.
`magma_r` (reverse magma color scale) is the preferred color scheme
`map_style="https://basemaps.cartocdn.com/gl/positron-nolabels-gl-style/style.json"`
`CENTER_LON, CENTER_LAT = -89.384, 43.068`
`BEARING=0`
You can use `geom_4326_geojson` for geometries if preferred for mapping, otherwise `geom` will be a WKB in the local CRS.

### Slight 3D extrusion
For a subtle 3D "flair" on choropleth-style maps (e.g. `PolygonLayer` with `extruded=True`), defaults tuned against `fact_sites`:
- `PITCH = 15` (range 5-45 explored; pitch affects perceived height more than the elevation scale does — 45 makes even modest elevation read as a dramatic skyline)
- `ZOOM = 13` for a city-wide view that still shows a hint of relief (elevation is imperceptible at zoom 12 and below)
- Clip the metric at the 95th percentile before using it for elevation (`ELEVATION_CLIP_PERCENTILE = 0.95`), so a handful of outliers don't dominate the height scale
- Color scale is trimmed independently at the 2nd/98th percentiles (`mc.color_bounds()`), not just the top — trimming only the top (or not at all) let a few outliers wash most parcels into one end of the colormap
- `ELEVATION_SCALE` (meters per unit of the clipped metric) tuned per metric's scale; for taxes-per-sqft-of-lot (clipped p95 ≈ 3.1) a scale of `5` looked right
- Validate visually via Playwright screenshots at parcel-level zoom (~16), not just the city-wide default — extrusion is invisible zoomed out

### Shared `mapkit` package + event folders
Map-building logic lives in `mapkit/` (an installed package, see `pyproject.toml`'s `[build-system]`/`[tool.hatch...]` — this is what makes `import mapkit` resolve from any subfolder script run via `uv run`):
- `mapkit/base.py`: primitives (`connect`, `to_color`, `extract_polygon`, `elevation_scale_for_target`, `build_layer`, `render_deck`, `district_outline_layer`, `legend_html`).
- `mapkit/maptypes.py`: one function per map type (e.g. `taxes_per_sqft_3d(output_path, extra_layers=None)`) containing the actual query/color/elevation logic.

Each presentation/event gets its own folder (e.g. `general/`, `d11_bookclub_6_24_26/`) with thin wrapper scripts that just call into `mapkit.maptypes`, optionally passing `extra_layers` — e.g. `mapkit.base.district_outline_layer("District 11")` to overlay an alder district boundary (flat, unfilled `PolygonLayer`, `stroked=True`/`filled=False`) on top of the same city-wide data. To add a new event: copy a folder's wrapper scripts and adjust `extra_layers`/output paths, not the underlying map logic.

Every map type passes a `legend_html=mc.legend_html(...)` into `render_deck`, which injects it as a fixed-position box in the lower-right corner (a gradient bar + min/max labels for continuous metrics via `vmin`/`vmax`, or a color swatch via `swatch_color` for binary/flag maps). Follow this pattern for any new map type rather than inventing a new legend approach.

# Feedback loop
Use playwright to take screenshots of any html-based visuals to evaluate the work.