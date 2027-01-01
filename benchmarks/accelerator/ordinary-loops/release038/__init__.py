"""Run the 0.38 reader with the unchanged arithmetic shared by both releases."""
from pathlib import Path

__path__.append(str(Path(__file__).resolve().parents[4] / "speedups"))
