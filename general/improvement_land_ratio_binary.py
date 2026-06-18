"""Flat map flagging sites where improvement value < land value (fact_sites)."""

from pathlib import Path

from mapkit.maptypes import improvement_land_ratio_binary

if __name__ == "__main__":
    improvement_land_ratio_binary(Path(__file__).parent / "improvement_land_ratio_binary.html")
