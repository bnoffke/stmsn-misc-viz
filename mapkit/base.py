"""Shared helpers for pydeck PolygonLayer maps on fact_sites (see CLAUDE.md visual preferences)."""

import json
import os
from pathlib import Path

import duckdb
import matplotlib as mpl
import pydeck as pdk
import pydeck.bindings.json_tools as pdk_json_tools

DB_PATH = "/home/bnoffke/stmsn_dbt/target/stmsn-prod.duckdb"
MAP_STYLE = "https://basemaps.cartocdn.com/gl/positron-nolabels-gl-style/style.json"
CENTER_LON, CENTER_LAT = -89.384, 43.068
BEARING = 0


def connect() -> duckdb.DuckDBPyConnection:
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
    return con


def to_color(value: float, vmin: float, vmax: float, cmap: str = "magma_r") -> list[int]:
    t = 0.0 if vmax == vmin else (value - vmin) / (vmax - vmin)
    r, g, b, _ = mpl.colormaps[cmap](t)
    return [int(r * 255), int(g * 255), int(b * 255)]


def _round_nested(coords, decimals: int):
    if isinstance(coords, list):
        return [_round_nested(c, decimals) for c in coords]
    return round(coords, decimals)


def extract_polygon(geojson_str: str, decimals: int = 6) -> list:
    """Parse a GeoJSON geometry's coordinates, rounded to `decimals` places (~11cm at 6dp) — plenty for parcel-level maps, and far less to ship to the browser than the source's full float64 precision."""
    coords = json.loads(geojson_str)["coordinates"]
    return _round_nested(coords, decimals)


def elevation_scale_for_target(p95_value: float, target_meters: float = 15) -> float:
    """Scale factor so a metric's clipped p95 value extrudes to ~target_meters, keeping the 'slight' look consistent across maps."""
    return target_meters / p95_value


def color_bounds(series, low_percentile: float = 0.02, high_percentile: float = 0.98) -> tuple[float, float]:
    """vmin/vmax for color scaling, trimmed at both ends so a few outliers don't wash out the whole scale."""
    return series.quantile(low_percentile), series.quantile(high_percentile)


def _gradient_css(vmin: float, vmax: float, cmap: str = "magma_r", stops: int = 6) -> str:
    """CSS linear-gradient color-stop list matching to_color()'s mapping, so the legend bar matches the rendered fill colors exactly."""
    parts = []
    for i in range(stops):
        t = i / (stops - 1)
        value = vmin + t * (vmax - vmin)
        r, g, b = to_color(value, vmin, vmax, cmap)
        parts.append(f"rgb({r},{g},{b}) {t * 100:.0f}%")
    return ", ".join(parts)


def legend_html(
    title: str,
    *,
    vmin: float | None = None,
    vmax: float | None = None,
    cmap: str = "magma_r",
    value_prefix: str = "",
    value_format: str = "{:,.2f}",
    swatch_color: tuple[int, int, int] | None = None,
) -> str:
    """A small fixed-position legend box: gradient bar + min/max labels for continuous metrics, or a color swatch for binary/flag maps."""
    if swatch_color is not None:
        body = (
            '<div style="display:flex;align-items:center;gap:6px;">'
            f'<span style="width:14px;height:14px;border-radius:2px;'
            f'background:rgb{tuple(swatch_color)};display:inline-block;"></span>'
            f"<span>{title}</span></div>"
        )
    else:
        gradient = _gradient_css(vmin, vmax, cmap)
        min_label = f"{value_prefix}{value_format.format(vmin)}"
        max_label = f"{value_prefix}{value_format.format(vmax)}"
        body = (
            f'<div style="font-weight:600;margin-bottom:4px;">{title}</div>'
            f'<div style="width:160px;height:12px;border-radius:2px;'
            f'background:linear-gradient(to right, {gradient});"></div>'
            f'<div style="display:flex;justify-content:space-between;'
            f'font-size:11px;margin-top:2px;"><span>{min_label}</span><span>{max_label}</span></div>'
        )
    return (
        '<div style="position:fixed;bottom:20px;right:20px;'
        "background:rgba(255,255,255,0.9);padding:10px 14px;border-radius:4px;"
        "font-family:sans-serif;font-size:13px;box-shadow:0 1px 4px rgba(0,0,0,0.3);"
        f'z-index:1;">{body}</div>'
    )


def build_layer(
    df,
    *,
    get_fill_color: str,
    extruded: bool,
    get_elevation: str | None = None,
) -> pdk.Layer:
    return pdk.Layer(
        "PolygonLayer",
        df,
        get_polygon="polygon",
        extruded=extruded,
        get_elevation=get_elevation,
        get_fill_color=get_fill_color,
        pickable=True,
    )


def district_outline_layer(
    district_name: str,
    year: int | None = None,
    line_color: tuple[int, int, int] = (50, 255, 50),
    line_width_min_pixels: int = 4,
) -> pdk.Layer:
    """A flat, unfilled PolygonLayer outlining a single alder district's boundary."""
    con = connect()
    df = con.sql(
        """
        SELECT geom_4326_geojson
        FROM fact_alder_districts
        WHERE alder_district_name = ?
          AND year_number = coalesce(?, (SELECT max(year_number) FROM fact_alder_districts))
        """,
        params=[district_name, year],
    ).df()
    df["polygon"] = df["geom_4326_geojson"].apply(extract_polygon)
    df = df.drop(columns=["geom_4326_geojson"])
    return pdk.Layer(
        "PolygonLayer",
        df,
        get_polygon="polygon",
        stroked=True,
        filled=False,
        get_line_color=list(line_color),
        line_width_min_pixels=line_width_min_pixels,
        extruded=False,
    )


def render_deck(
    layers: list[pdk.Layer],
    *,
    pitch: float,
    zoom: float,
    output_path: str,
    tooltip_text: str | None = None,
    legend_html: str | None = None,
) -> None:
    view_state = pdk.ViewState(
        longitude=CENTER_LON,
        latitude=CENTER_LAT,
        zoom=zoom,
        pitch=pitch,
        bearing=BEARING,
    )

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style=MAP_STYLE,
        tooltip={"text": tooltip_text} if tooltip_text else False,
    )

    def _compact_serialize(serializable):
        return json.dumps(serializable, sort_keys=True, default=pdk_json_tools.default_serialize, separators=(",", ":"))

    original_serialize = pdk_json_tools.serialize
    pdk_json_tools.serialize = _compact_serialize
    try:
        deck.to_html(str(output_path))
    finally:
        pdk_json_tools.serialize = original_serialize

    if legend_html:
        path = Path(output_path)
        path.write_text(path.read_text().replace("</body>", f"{legend_html}</body>"))
