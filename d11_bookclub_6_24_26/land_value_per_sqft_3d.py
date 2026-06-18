"""Same as general/land_value_per_sqft_3d.py, with the District 11 boundary outlined for the 2026-06-24 bookclub."""

from pathlib import Path

from mapkit.base import district_outline_layer
from mapkit.maptypes import land_value_per_sqft_3d

if __name__ == "__main__":
    outline = district_outline_layer("District 11")
    land_value_per_sqft_3d(Path(__file__).parent / "land_value_per_sqft_3d.html", extra_layers=[outline])
