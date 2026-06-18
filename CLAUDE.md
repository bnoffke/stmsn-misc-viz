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
(see `/home/bnoffke/.local/bin/duckquery` for the reference pattern — it's a quick CLI for ad hoc `DESCRIBE`/schema lookups against this same data.)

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
- Clip the metric at the 95th percentile before using it for elevation (`ELEVATION_CLIP_PERCENTILE = 0.95`), so a handful of outliers don't dominate the height scale — color can still use the unclipped value
- `ELEVATION_SCALE` (meters per unit of the clipped metric) tuned per metric's scale; for taxes-per-sqft-of-lot (clipped p95 ≈ 3.1) a scale of `5` looked right
- Validate visually via Playwright screenshots at parcel-level zoom (~16), not just the city-wide default — extrusion is invisible zoomed out

# Feedback loop
Use playwright to take screenshots of any html-based visuals to evaluate the work.