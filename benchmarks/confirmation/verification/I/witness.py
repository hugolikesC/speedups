"""Run beside check.py to see the list-subclass boundary without changing K."""
from pathlib import Path
import runpy
import sys


class FoldedLines(list):
    def __eq__(self, other):
        return list(map(str.casefold, self)) == list(map(str.casefold, other))


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[2] / "K" / "candidate.py"
    run = runpy.run_path(str(sys.argv[1] if len(sys.argv) > 1 else default))["run"]
    rows = FoldedLines(["a"] * 8)
    rows[2] = "A"
    print("Direct", list(map(ord, rows)))
    print("List subtype", run(ord, rows))
    print("Built-in list", run(ord, list(rows)))
