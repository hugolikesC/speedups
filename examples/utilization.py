"""Summarize overlapping bookings over one or more windows, with integer times."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import IntervalIndex


def intervals(path):
    with path.open(encoding="utf-8", newline="") as source:
        for line, row in enumerate(csv.reader(source, strict=True), 1):
            try:
                a, b = map(int, row)
                if a > b:
                    raise ValueError
            except ValueError as e:
                raise ValueError(f"{path}, row {line} needs integer start,stop with start <= stop") from e
            yield a, b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bookings", type=Path, help="CSV of start,stop pairs without a header")
    parser.add_argument("windows", type=Path, help="CSV of query start,stop pairs without a header")
    args = parser.parse_args()
    try:
        calendar = IntervalIndex(intervals(args.bookings))
        windows = list(intervals(args.windows))
    except (OSError, ValueError, csv.Error) as e:
        parser.error(str(e))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["start", "stop", "overlaps", "total", "covered", "peak"])
    for a, b in windows:
        out.writerow([a, b, *calendar.query(a, b)])


if __name__ == "__main__":
    main()
