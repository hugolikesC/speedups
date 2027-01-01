"""Run the 0.37 reader with the unchanged arithmetic shared by both releases."""
from pathlib import Path

# Version 0.39 still used the same single-call engine as 0.37.
__path__.append(str(Path(__file__).resolve().parent.parent / "release039"))
__path__.append(str(Path(__file__).resolve().parents[4] / "speedups"))
