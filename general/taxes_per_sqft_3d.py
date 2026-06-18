"""Slight-3D map of total taxes per sqft of lot, by site (fact_sites)."""

from pathlib import Path

from mapkit.maptypes import taxes_per_sqft_3d

if __name__ == "__main__":
    taxes_per_sqft_3d(Path(__file__).parent / "taxes_per_sqft_3d.html")
