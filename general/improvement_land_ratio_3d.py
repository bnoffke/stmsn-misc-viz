"""Slight-3D map of improvement:land value ratio, by site (fact_sites)."""

from pathlib import Path

from mapkit.maptypes import improvement_land_ratio_3d

if __name__ == "__main__":
    improvement_land_ratio_3d(Path(__file__).parent / "improvement_land_ratio_3d.html")
