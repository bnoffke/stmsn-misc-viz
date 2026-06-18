"""Map-building logic for each metric, shared across event folders (see mapkit.base for primitives)."""

import pydeck as pdk

from . import base as mc

PITCH = 15  # 5-45
ZOOM = 12
CLIP_PERCENTILE = 0.95  # clip outliers before scaling color and/or elevation


def taxes_per_sqft_3d(output_path, extra_layers: list[pdk.Layer] | None = None) -> None:
    """Slight-3D map of total taxes per sqft of lot, by site (fact_sites)."""
    con = mc.connect()
    df = con.sql(
        f"""
        SELECT
            geom_4326_geojson,
            total_taxes_per_sqft_lot,
            least(total_taxes_per_sqft_lot,
                  quantile_cont(total_taxes_per_sqft_lot, {CLIP_PERCENTILE})
                  over ()) AS taxes_per_sqft_clipped
        FROM fact_sites
        WHERE parcel_year = (SELECT max(parcel_year) FROM fact_sites)
          AND total_taxes_per_sqft_lot IS NOT NULL
          AND total_taxes_per_sqft_lot > 0
          AND json_extract_string(geom_4326_geojson, 'type') = 'Polygon'
        """
    ).df()

    color_vmin, color_vmax = mc.color_bounds(df["total_taxes_per_sqft_lot"])
    df["fill_color"] = df["total_taxes_per_sqft_lot"].apply(mc.to_color, vmin=color_vmin, vmax=color_vmax)
    df["polygon"] = df["geom_4326_geojson"].apply(mc.extract_polygon)

    p95 = df["taxes_per_sqft_clipped"].max()
    elevation_scale = mc.elevation_scale_for_target(p95)
    df["elevation"] = (df["taxes_per_sqft_clipped"] * elevation_scale).round(2)
    df["total_taxes_per_sqft_lot"] = df["total_taxes_per_sqft_lot"].round(2)
    df = df.drop(columns=["geom_4326_geojson", "taxes_per_sqft_clipped"])

    layer = mc.build_layer(df, get_elevation="elevation", get_fill_color="fill_color", extruded=True)
    mc.render_deck(
        [layer, *(extra_layers or [])],
        pitch=PITCH,
        zoom=ZOOM,
        output_path=output_path,
        tooltip_text="Taxes per sqft of lot: {total_taxes_per_sqft_lot}",
        legend_html=mc.legend_html(
            "Total Taxes per Sq Ft of Lot", vmin=color_vmin, vmax=color_vmax, value_prefix="$"
        ),
    )


def land_value_per_sqft_3d(output_path, extra_layers: list[pdk.Layer] | None = None) -> None:
    """Slight-3D map of land value per sqft of lot, by site (fact_sites)."""
    con = mc.connect()
    df = con.sql(
        f"""
        SELECT
            geom_4326_geojson,
            land_value_per_sqft_lot,
            least(land_value_per_sqft_lot,
                  quantile_cont(land_value_per_sqft_lot, {CLIP_PERCENTILE})
                  over ()) AS land_value_per_sqft_clipped
        FROM fact_sites
        WHERE parcel_year = (SELECT max(parcel_year) FROM fact_sites)
          AND current_land_value > 0
          AND json_extract_string(geom_4326_geojson, 'type') = 'Polygon'
        """
    ).df()

    color_vmin, color_vmax = mc.color_bounds(df["land_value_per_sqft_lot"])
    df["fill_color"] = df["land_value_per_sqft_lot"].apply(mc.to_color, vmin=color_vmin, vmax=color_vmax)
    df["polygon"] = df["geom_4326_geojson"].apply(mc.extract_polygon)

    p95 = df["land_value_per_sqft_clipped"].max()
    elevation_scale = mc.elevation_scale_for_target(p95)
    df["elevation"] = (df["land_value_per_sqft_clipped"] * elevation_scale).round(2)
    df["land_value_per_sqft_lot"] = df["land_value_per_sqft_lot"].round(2)
    df = df.drop(columns=["geom_4326_geojson", "land_value_per_sqft_clipped"])

    layer = mc.build_layer(df, get_elevation="elevation", get_fill_color="fill_color", extruded=True)
    mc.render_deck(
        [layer, *(extra_layers or [])],
        pitch=PITCH,
        zoom=ZOOM,
        output_path=output_path,
        tooltip_text="Land value per sqft of lot: {land_value_per_sqft_lot}",
        legend_html=mc.legend_html(
            "Land Value per Sq Ft of Lot", vmin=color_vmin, vmax=color_vmax, value_prefix="$"
        ),
    )


def improvement_land_ratio_3d(output_path, extra_layers: list[pdk.Layer] | None = None) -> None:
    """Slight-3D map of improvement:land value ratio, by site (fact_sites).

    The ratio has extreme outliers (max ~4588 vs p95 ~5.76, from sites with
    near-zero land value); elevation is clipped at the 95th percentile, and
    color is trimmed at the 2nd/98th percentiles (mc.color_bounds).
    """
    con = mc.connect()
    df = con.sql(
        f"""
        SELECT
            geom_4326_geojson,
            current_improvement_value / current_land_value AS improvement_land_ratio,
            least(current_improvement_value / current_land_value,
                  quantile_cont(current_improvement_value / current_land_value, {CLIP_PERCENTILE})
                  over ()) AS improvement_land_ratio_clipped
        FROM fact_sites
        WHERE parcel_year = (SELECT max(parcel_year) FROM fact_sites)
          AND current_land_value > 0
          AND json_extract_string(geom_4326_geojson, 'type') = 'Polygon'
        """
    ).df()

    color_vmin, color_vmax = mc.color_bounds(df["improvement_land_ratio"])
    df["fill_color"] = df["improvement_land_ratio"].apply(mc.to_color, vmin=color_vmin, vmax=color_vmax)
    df["polygon"] = df["geom_4326_geojson"].apply(mc.extract_polygon)

    p95 = df["improvement_land_ratio_clipped"].max()
    elevation_scale = mc.elevation_scale_for_target(p95)
    df["elevation"] = (df["improvement_land_ratio_clipped"] * elevation_scale).round(2)
    df["improvement_land_ratio"] = df["improvement_land_ratio"].round(2)
    df = df.drop(columns=["geom_4326_geojson", "improvement_land_ratio_clipped"])

    layer = mc.build_layer(df, get_elevation="elevation", get_fill_color="fill_color", extruded=True)
    mc.render_deck(
        [layer, *(extra_layers or [])],
        pitch=PITCH,
        zoom=ZOOM,
        output_path=output_path,
        tooltip_text="Improvement:land value ratio: {improvement_land_ratio}",
        legend_html=mc.legend_html("Improvement : Land Value Ratio", vmin=color_vmin, vmax=color_vmax),
    )


def improvement_land_ratio_binary(output_path, extra_layers: list[pdk.Layer] | None = None) -> None:
    """Flat map flagging sites where improvement value < land value (fact_sites)."""
    flag_color = [200, 30, 30]

    con = mc.connect()
    df = con.sql(
        """
        SELECT geom_4326_geojson
        FROM fact_sites
        WHERE parcel_year = (SELECT max(parcel_year) FROM fact_sites)
          AND current_land_value > 0
          AND current_improvement_value / current_land_value < 1
          AND json_extract_string(geom_4326_geojson, 'type') = 'Polygon'
        """
    ).df()

    df["polygon"] = df["geom_4326_geojson"].apply(mc.extract_polygon)
    df["fill_color"] = [flag_color] * len(df)
    df = df.drop(columns=["geom_4326_geojson"])

    layer = mc.build_layer(df, get_fill_color="fill_color", extruded=False)
    mc.render_deck(
        [layer, *(extra_layers or [])],
        pitch=PITCH,
        zoom=ZOOM,
        output_path=output_path,
        legend_html=mc.legend_html("Improvement Value < Land Value", swatch_color=flag_color),
    )
