"""Paired in-process CSV benchmark on temporary files with a warm OS cache.

    python3 csv_bench.py --files 4 --rows 2048 --trials 4

Direct trusts the generated schema. Fresh validates every row through the
pipeline. Update opens and closes a SQLite store on each call, starting
empty in each trial. Memo retains raw files and parsed sums in one Python
dictionary for each trial. It uses the same validated parser as fresh and
assumes a fixed runtime and schema. Timers include input reads and hashing,
lookups and commits. Generation, input edits and correctness checks are
outside timers. The total includes all six calls, including the cold start.
"""

import argparse
from collections import Counter
import csv
import os
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from csv_example import _parse, summarize


def direct(paths):
    sums = Counter()
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            next(reader)
            for group, value in reader:
                sums[group] += int(value)
    return dict(sums)


def memoized(paths, table):
    """A live-process alternative. Every distinct file stays in RAM."""
    sums = Counter()
    for path in paths:
        raw = path.read_bytes()
        if raw not in table:
            table[raw] = _parse(raw, {})
        sums.update(table[raw])
    return dict(sums)


def dataset(files, rows, delta):
    """Accumulate the oracle from integers before formatting the CSV bytes."""
    data, sums = [], {}
    for i in range(files):
        lines = ["group,value\n"]
        for j in range(rows):
            group = f"file-{i}" if j == 0 else f"g{j % 16}"
            value = delta + (10 if j == 0 else (j + i) % 101 - 50)
            sums[group] = sums.get(group, 0) + value
            lines.append(f"{group},{value:+03d}\n")
        data.append("".join(lines).encode("ascii"))
    return data, sums


def scenarios(files, rows, names):
    base, sums = dataset(files, rows, 0)
    full, rewritten = dataset(files, rows, 2)
    one = [base[0].replace(b",+10\n", b",+11\n", 1), *base[1:]]
    same = [one[0].replace(b",+11\n", b",011\n", 1), *base[1:]]
    changed = sums | {"file-0": 11}
    return [
        ("cold", base, sums, names),
        ("repeat", base, sums, set()),
        ("one", one, changed, {"part-0", "totals"}),
        ("equivalent", same, changed, {"part-0"}),
        ("all", full, rewritten, names),
        ("revert", base, sums, set()),
    ]


def install(paths, data, previous):
    for i, (path, raw) in enumerate(zip(paths, data)):
        if previous is None:
            path.write_bytes(raw)
        elif previous[i] != raw:
            old = path.stat()
            path.write_bytes(raw)
            os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns))
            new = path.stat()
            if (new.st_size, new.st_mtime_ns) != (old.st_size, old.st_mtime_ns):
                raise AssertionError("file metadata changed")


def benchmark(files, rows, trials):
    names = {"totals"} | {f"part-{i}" for i in range(files)}
    cases = scenarios(files, rows, names)
    samples = {case: [] for case, *_ in cases}
    samples["total"] = []
    for trial in range(trials):
        with TemporaryDirectory() as folder:
            paths = [Path(folder) / f"{i}.csv" for i in range(files)]
            db = Path(folder) / "results.sqlite"
            previous, total = None, [0, 0, 0, 0]
            table = {}
            for step, (case, data, expected, work) in enumerate(cases):
                install(paths, data, previous)
                previous = data
                times = [0, 0, 0, 0]
                n_cached = len(table)
                for offset in range(4):
                    method = (offset + trial + step) % 4
                    start = perf_counter_ns()
                    if method == 0:
                        sums = direct(paths)
                    elif method == 3:
                        sums = memoized(paths, table)
                    else:
                        result = summarize(paths, db if method == 2 else None)
                        sums = result.outputs["totals"]
                    times[method] = perf_counter_ns() - start
                    total[method] += times[method]
                    if sums != expected:
                        raise AssertionError((case, method, "wrong totals"))
                    if method == 3:
                        if len(table) - n_cached != len(work - {"totals"}):
                            raise AssertionError((case, "wrong memo work"))
                    elif method:
                        done = work if method == 2 else names
                        if (sorted(result.executed) != sorted(done) or
                                sorted(result.hits) != sorted(names - done)):
                            raise AssertionError((case, method, "wrong work"))
                samples[case].append(times)
            samples["total"].append(total)

    calls = {case: len(work) for case, _, _, work in cases}
    calls["total"] = sum(calls.values())
    for case, timings in samples.items():
        ms = [median(values) / 1e6 for values in zip(*timings)]
        ratios = [median(t[i] / t[2] for t in timings) for i in (0, 1, 3)]
        yield (rows, case, calls[case], *ms, *ratios)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--files", type=int, default=4)
    parser.add_argument("--rows", type=int, default=2048)
    parser.add_argument("--trials", type=int, default=4)
    args = parser.parse_args()
    if min(args.files, args.rows, args.trials) < 1:
        parser.error("all sizes and trial counts must be positive")
    print(f"{args.files} synthetic files, {args.trials} paired trials, warm OS cache")
    print("Medians in ms and paired ratios. Calls count handlers in update mode.")
    print("Memo retains exact input bytes and validated per-file sums in memory.")
    print(" rows/file  case         calls    direct     fresh    update      memo"
          "   direct/update  fresh/update  memo/update")
    for rows in dict.fromkeys((1, args.rows)):
        for record in benchmark(args.files, rows, args.trials):
            print(("{:10d}  {:11s} {:5d}" + " {:9.3f}" * 4 + " {:13.2f}" * 3).format(*record))


if __name__ == "__main__":
    main()
