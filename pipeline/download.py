"""Download public weather and radiation archive subsets for the published grid."""

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VARIABLES = [
    "temperature_2m",
    "dew_point_2m",
    "wind_u_component_10m",
    "wind_v_component_10m",
    "precipitation",
    "snowfall_water_equivalent",
]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=["annual", "chunks", "radiation", "all"])
    stage = cli.parse_args().stage
    commands = {
        "annual": ["fetch_open_era5.py", *VARIABLES],
        "chunks": ["fetch_recent_era5.py", *VARIABLES],
        "radiation": ["fetch_radiation.py"],
    }
    for key, (script, *args) in commands.items():
        if stage in (key, "all"):
            subprocess.run([sys.executable, str(HERE / script), *args], check=True)
