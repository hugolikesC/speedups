"""Compare widths and the longest lines across ordered local versions."""

import argparse
from dataclasses import asdict
import json
from statistics import median
import sys

from . import analyze, directory_files


def _runtime():
    return sys.implementation.name + " " + ".".join(map(str, sys.version_info[:3]))


def show(report):
    print(f"Version  Bytes  Rows  Nonempty  Over {report.width}  Widest (row/bytes)")
    for i, item in enumerate(report.versions, 1):
        pairs = "  ".join(f"{line}/{size}" for line, size in item.widest)
        print(f"{i:7d} {item.byte_count:6d} {item.rows:5d} {item.nonempty:9d} "
              f"{item.over_width:8d}  {pairs}")
    full = sum(v.byte_count for v in report.versions)
    print(f"Verified {len(report.versions)} versions, {full} bytes in total")
    print(f"SnapshotReducer scan calls {report.scan_calls}, bytes submitted {report.scan_bytes}, "
          f"merges {report.merges}")
    print(f"TopK builds {report.rank_builds}, replacement pairs {report.rank_edits}")
    print(f"Input SHA-256 {report.input_sha256}")
    if report.timings_ns:
        print(f"Whole-stream times including reads, {len(report.timings_ns)} passes per method "
              f"on {_runtime()}")
        baseline = median(row.package for row in report.timings_ns)
        print("Method    Median ms     Min ms     Max ms     Ratio")
        for name in ("sort", "heap", "package"):
            ms = [getattr(row, name) / 1e6 for row in report.timings_ns]
            ratio = median(getattr(row, name) for row in report.timings_ns) / baseline
            print(f"{name:8s} {median(ms):10.4f} {min(ms):10.4f} {max(ms):10.4f} {ratio:9.3f}")
        print("Ratio divides each median by the package median. Above 1 favors the package.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("files", nargs="*", help="versions in the given order")
    p.add_argument("--directory", metavar="DIR", help="versions in byte-sorted filename order")
    p.add_argument("--pattern", help="optional basename glob for --directory")
    p.add_argument("--top", type=int, default=5, help="number of widest rows (default 5)")
    p.add_argument("--width", type=int, default=88, help="highlight rows wider than this many bytes")
    p.add_argument("--repeat", type=int, default=0, help="repeat all three methods, 3 extra reads per repeat")
    p.add_argument("--json", action="store_true", help="emit one JSON report including raw nanoseconds")
    args = p.parse_args(argv)
    if (args.directory is None) == (not args.files):
        p.error("supply an ordered list of files or --directory DIR")
    if args.pattern is not None and args.directory is None:
        p.error("--pattern requires --directory")
    try:
        paths = args.files if args.directory is None else directory_files(
            args.directory, "*" if args.pattern is None else args.pattern)
        report = analyze(paths, top=args.top, width=args.width, repeat=args.repeat)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        p.error(str(exc))
    if args.json:
        print(json.dumps(dict(python=_runtime(), **asdict(report)), separators=(",", ":")))
    else:
        show(report)


if __name__ == "__main__":
    main()
