"""Regenerate the native two-key sorting report from the archived trials."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ties"))
from tables import main

if __name__ == "__main__":
    main(native=True)
