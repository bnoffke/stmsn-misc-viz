"""Slight-3D map of land value per sqft of lot, by site (fact_sites)."""

from pathlib import Path

from mapkit.maptypes import land_value_per_sqft_3d

if __name__ == "__main__":
    land_value_per_sqft_3d(Path(__file__).parent / "land_value_per_sqft_3d.html")
