"""Sum UTF-8 CSV files with header group,value and signed decimal integers.

    python3 csv_example.py a.csv b.csv
    python3 csv_example.py --cache results.sqlite a.csv b.csv
    python3 csv_example.py --cache results.sqlite --replay a.csv b.csv

Each occurrence of a file counts. Every invocation reads every input, but
only new byte strings need parsing on update. The database retains group
names and totals. Use a dedicated local cache for trusted data.
"""

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sqlite3
import sys

from replay import CorruptRecord, Node, ReplayConflict, ReplayMiss, Store, run


def _parse(raw, inputs):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""),
                      dialect=csv.excel, strict=True)
    if next(rows, None) != ["group", "value"]:
        raise ValueError("expected group,value header")
    sums = Counter()
    for row in rows:
        if len(row) != 2 or not row[0]:
            raise ValueError(f"invalid group or column count at line {rows.line_num}")
        group, text = row
        digits = text[1:] if text.startswith(("+", "-")) else text
        if not (digits.isascii() and digits.isdigit()):
            raise ValueError(f"invalid signed integer at line {rows.line_num}")
        sums[group] += int(text)
    return dict(sums)


def _combine(params, inputs):
    totals = Counter()
    for sums in inputs.values():
        totals.update(sums)  # Keep zero and negative totals.
    return dict(totals)


def summarize(paths, cache=None, *, replay_only=False):
    """Return a replay Result. The final dictionary is outputs["totals"]."""
    if isinstance(paths, (str, Path)):
        paths = [paths]
    files = [Path(p) for p in paths]
    if not files:
        raise ValueError("supply at least one CSV file")
    if replay_only and cache is None:
        raise ValueError("strict replay requires a cache")
    if cache is not None:
        # Include SQLite sidecars even when the database does not yet exist.
        for base in {Path(cache).absolute(), Path(cache).resolve()}:
            for suffix in ("", "-journal", "-wal", "-shm"):
                reserved = Path(str(base) + suffix)
                if reserved.exists() and any(reserved.samefile(p) for p in files):
                    raise ValueError("cache, journals and CSV inputs must be separate")
    nodes = [Node(f"part-{i}", "csv.group", "1", path.read_bytes(), checkpoint=True)
             for i, path in enumerate(files)]
    nodes.append(Node("totals", "csv.sum", "1", {}, {n.name: n.name for n in nodes}))
    handlers = {"csv.group": _parse, "csv.sum": _combine}
    # A limit change can turn a previously valid file into a parse error.
    digits = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    runtime = ".".join(map(str, sys.version_info[:3]))
    scope = f"csv/v1/{sys.implementation.name}/{runtime}/{csv.field_size_limit()}/{digits}"
    if cache is None:
        return run(nodes, handlers, mode="fresh", namespace=scope)
    with Store(cache, readonly=replay_only) as db:
        return run(nodes, handlers, db, mode="replay" if replay_only else "update",
                   namespace=scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", type=Path, nargs="+")
    parser.add_argument("--cache", type=Path, help="create or update this SQLite file")
    parser.add_argument("--replay", action="store_true", help="require existing recordings")
    args = parser.parse_args()
    try:
        result = summarize(args.paths, args.cache, replay_only=args.replay)
    except (OSError, ValueError, csv.Error, sqlite3.Error, CorruptRecord,
            ReplayConflict, ReplayMiss) as exc:
        parser.error(str(exc))
    print(json.dumps(result.outputs["totals"], sort_keys=True))
    print(f"executed={len(result.executed)} hits={len(result.hits)}", file=sys.stderr)


if __name__ == "__main__":
    main()
