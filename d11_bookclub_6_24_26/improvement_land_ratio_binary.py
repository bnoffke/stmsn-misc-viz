"""Same as general/improvement_land_ratio_binary.py, with the District 11 boundary outlined for the 2026-06-24 bookclub."""

from pathlib import Path

from mapkit.base import district_outline_layer
from mapkit.maptypes import improvement_land_ratio_binary

if __name__ == "__main__":
    outline = district_outline_layer("District 11")
    improvement_land_ratio_binary(Path(__file__).parent / "improvement_land_ratio_binary.html", extra_layers=[outline])
