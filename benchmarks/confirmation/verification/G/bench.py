"""Compare direct, dictionary, equal-segment and locked K on repeated menus."""

import argparse
from hashlib import sha256
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
from time import perf_counter_ns

from workload import fresh, read_pinned, render, sidebar, templates


K_SHA256 = "9f20ce93d3b2f0a3183d5c3b0fda954ca3ba31385d399e98fec6bb25189f9b50"


def _map(fn, rows):
    out = list(map(fn, rows))
    if len(out) != len(rows):
        raise RuntimeError("callback raised StopIteration")
    return out


def direct(fn, rows):
    return _map(fn, rows), len(rows)


class Answers(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, row):
        result = self.fn(row)
        self[row] = result
        return result


def dictionary(fn, rows):
    table = Answers(fn)
    return _map(table.__getitem__, rows), len(table)


def segments(fn, rows):
    """Guess a period, then verify exact matches against the first template."""
    n = len(rows)
    period = n
    for i in range(min(3, n // 2)):
        try:
            repeat = rows.index(rows[i], i + 1, i + 1 + n // 2)
        except ValueError:
            continue
        period = min(period, repeat - i)
    if period == n:
        return dictionary(fn, rows)

    head = rows[:period]
    answers = _map(fn, head)
    copies, tail = divmod(n, period)
    out = answers * copies
    out.extend(answers[:tail])
    calls = period
    repairs = None
    block = head * min(copies, max(1, 512 // period))
    for start in range(period, n, len(block)):
        part = rows[start:start + len(block)]
        expected = block if len(part) == len(block) else block[:len(part)]
        if part == expected:
            continue
        if repairs is None:
            repairs = dict(zip(head, answers))
        for j, row in enumerate(part):
            if row != expected[j]:
                if row not in repairs:
                    repairs[row] = fn(row)
                    calls += 1
                out[start + j] = repairs[row]
    return out, calls


def options(timed=False):
    parser = argparse.ArgumentParser(description=__doc__)
    root = (Path(__file__).resolve().parent / "../../../..").resolve()
    parser.add_argument("--repo", type=Path, default=root, help="local speedups checkout")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--readme", type=Path, help="local copy of the pinned README blob")
    mode.add_argument("--templates-only", action="store_true", help="skip Git data")
    if timed:
        parser.add_argument("--blocks", type=int, default=3, help="groups of four timed rounds")
        parser.add_argument("--seed", type=int, default=173, help="order randomization")
        parser.add_argument("--raw", action="store_true", help="print every time and call count")
    args = parser.parse_args()
    if timed and args.blocks < 1:
        parser.error("--blocks must be positive")
    return args


def load(args):
    # The executable dependency is the supplied public runner alone.
    source = args.repo / "benchmarks" / "confirmation" / "K" / "candidate.py"
    if not source.is_file() or sha256(source.read_bytes()).hexdigest() != K_SHA256:
        raise SystemExit("Missing or modified locked K/candidate.py. Check --repo.")
    runner = run_path(str(source))["run"]
    cases = templates()
    if not args.templates_only:
        raw = args.readme.read_bytes() if args.readme else read_pinned(args.repo)
        cases.append(sidebar(raw))
    return cases, {"direct": direct, "dict": dictionary, "segments": segments, "K": runner}


def schedule(methods, blocks, rng):
    # In each group every method occupies each slot once and follows
    # every other method once within a round.
    names = list(methods)
    for _ in range(blocks):
        rng.shuffle(names)
        shifts = list(range(4))
        rng.shuffle(shifts)
        for i in shifts:
            yield [names[(i + j) % 4] for j in (0, 1, 3, 2)]


def measure(name, records, methods, args):
    expected = list(map(render, fresh(records)))
    distinct = len(set(records))
    samples = {label: [] for label in methods}

    def once(label):
        rows = fresh(records)
        method = methods[label]
        start = perf_counter_ns()
        result, calls = method(render, rows)
        elapsed = perf_counter_ns() - start
        if type(result) is not list or result != expected or len(rows) != len(records):
            raise AssertionError((name, label, "answers"))
        if type(calls) is not int or not distinct <= calls <= len(rows):
            raise AssertionError((name, label, "calls"))
        return elapsed, calls

    for label in methods:
        once(label)
    for order in schedule(methods, args.blocks, Random(args.seed)):
        for label in order:
            samples[label].append(once(label))

    print(f"\n{name}   rows {len(records)}   distinct {distinct}   rounds {4*args.blocks}")
    print("method        wall_us    MAD_us     calls_min..max   median / K")
    k = median(t for t, _ in samples["K"])
    for label, trials in samples.items():
        times, counts = zip(*trials)
        mid = median(times)
        mad = median(abs(t - mid) for t in times)
        print(f"{label:10} {mid/1000:10.3f} {mad/1000:9.3f} "
              f"{min(counts):9}..{max(counts):5} {mid/k:11.3f}")
        if args.raw:
            print("  ns/calls", *(f"{ns}/{count}" for ns, count in trials))


if __name__ == "__main__":
    args = options(timed=True)
    batches, methods = load(args)
    for name, records in batches:
        measure(name, records, methods, args)
