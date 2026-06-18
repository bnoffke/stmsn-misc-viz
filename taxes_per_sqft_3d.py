"""Slight-3D pydeck map of total taxes per sqft of lot, by site (fact_sites)."""

import json
import os

import duckdb
import pydeck as pdk

DB_PATH = "/home/bnoffke/stmsn_dbt/target/stmsn-prod.duckdb"

# Visual preferences (see CLAUDE.md)
MAP_STYLE = "https://basemaps.cartocdn.com/gl/positron-nolabels-gl-style/style.json"
CENTER_LON, CENTER_LAT = -89.384, 43.068
BEARING = 0
COLOR_SCALE = "magma_r"

# 3D tuning knobs - keep these "slight", not a dramatic skyline
PITCH = 15  # 5-45
ELEVATION_CLIP_PERCENTILE = 0.95  # clip outliers before scaling elevation
ELEVATION_SCALE = 5  # meters per $/sqft of clipped value
ZOOM = 13


def load_sites() -> duckdb.DuckDBPyRelation:
    con = duckdb.connect(DB_PATH, read_only=True)
    con.execute("INSTALL spatial; LOAD spatial;")
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute(
        """
        CREATE OR REPLACE SECRET gcs_secret (
            TYPE GCS,
            KEY_ID ?,
            SECRET ?
        );
        """,
        [os.environ["GCS_KEY"], os.environ["GCS_SECRET"]],
    )
    return con.sql(
        f"""
        SELECT
            geom_4326_geojson,
            total_taxes_per_sqft_lot,
            least(total_taxes_per_sqft_lot,
                  quantile_cont(total_taxes_per_sqft_lot, {ELEVATION_CLIP_PERCENTILE})
                  over ()) AS taxes_per_sqft_clipped
        FROM fact_sites
        WHERE parcel_year = (SELECT max(parcel_year) FROM fact_sites)
          AND total_taxes_per_sqft_lot IS NOT NULL
          AND total_taxes_per_sqft_lot > 0
          AND json_extract_string(geom_4326_geojson, 'type') = 'Polygon'
        """
    ).df()


def to_color(value: float, vmin: float, vmax: float) -> list[int]:
    import matplotlib as mpl

    t = 0.0 if vmax == vmin else (value - vmin) / (vmax - vmin)
    r, g, b, _ = mpl.colormaps[COLOR_SCALE](t)
    return [int(r * 255), int(g * 255), int(b * 255)]


def main() -> None:
    df = load_sites()

    vmin, vmax = df["taxes_per_sqft_clipped"].min(), df["taxes_per_sqft_clipped"].max()
    df["fill_color"] = df["taxes_per_sqft_clipped"].apply(to_color, vmin=vmin, vmax=vmax)
    df["polygon"] = df["geom_4326_geojson"].apply(lambda g: json.loads(g)["coordinates"])
    df["elevation"] = df["taxes_per_sqft_clipped"] * ELEVATION_SCALE

    layer = pdk.Layer(
        "PolygonLayer",
        df,
        get_polygon="polygon",
        extruded=True,
        get_elevation="elevation",
        get_fill_color="fill_color",
        pickable=True,
    )

    view_state = pdk.ViewState(
        longitude=CENTER_LON,
        latitude=CENTER_LAT,
        zoom=ZOOM,
        pitch=PITCH,
        bearing=BEARING,
    )

    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        map_style=MAP_STYLE,
        tooltip={"text": "Taxes per sqft of lot: {total_taxes_per_sqft_lot}"},
    )
    deck.to_html("taxes_per_sqft_3d.html")


if __name__ == "__main__":
    main()
