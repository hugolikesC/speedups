"""Read one integer per line and answer window queries from comma-separated rows."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import RangeIndex


def windows(lines, n):
    for row_number, row in enumerate(csv.reader(lines, strict=True), start=1):
        if len(row) != 3:
            raise ValueError(f"query row {row_number} needs start,stop,percentile")
        start, stop, percent = map(int, row)
        if not 0 <= start < stop <= n or not 1 <= percent <= 100:
            raise ValueError(f"invalid window or percentile on query row {row_number}")
        rank = (percent * (stop - start) + 99) // 100 - 1
        yield start, stop, rank


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("samples", type=Path, help="text file with one integer per line")
    p.add_argument("queries", type=Path, help="CSV without header, start,stop,percentile")
    p.add_argument("--numpy", action="store_true", help="use NumPy 2+ with signed 64-bit data")
    args = p.parse_args()
    try:
        with args.samples.open(encoding="utf-8") as lines:
            data = list(map(int, lines))
        with args.queries.open(encoding="utf-8", newline="") as lines:
            rows = list(windows(lines, len(data)))
        if args.numpy:
            import numpy as np

            idx = RangeIndex.from_numpy(np.array(data, dtype=np.int64))
            result = idx.kth_numpy(np.array(rows, dtype=np.int64).reshape(-1, 3))
        else:
            idx = RangeIndex(data)
            result = [idx.kth(*q) for q in rows]
    except (ImportError, OSError, OverflowError, ValueError, csv.Error) as exc:
        p.error(str(exc))
    for value in result:
        print(value)


if __name__ == "__main__":
    main()
