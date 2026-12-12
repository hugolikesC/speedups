"""Compare replay granularity and local baselines on ordered inventory edits.

Inputs are nonempty sequences of signed 64-bit counts with valid zero-based edits.
"""

from array import array
from contextlib import ExitStack
from functools import reduce
from itertools import accumulate
from json import dumps
from random import Random
from statistics import median
from sys import argv, byteorder
from time import perf_counter_ns as clock

from replay import Node, Session, Store

SHIFT = 48  # Ten-minute intervals in eight hours
WEEK = 21 * SHIFT
WIDTHS = {"per-slot": 1, "week-json": WEEK, "shift-json": SHIFT,
          "week-bytes": WEEK, "day-bytes": 3 * SHIFT, "shift-bytes": SHIFT}
METHODS = (*WIDTHS, "direct", "memo", "index", "lazy")


def scan(deltas):
    total = low = high = 0
    for x in deltas:
        total += x
        if total < low:
            low = total
        elif total > high:
            high = total
    return [total, low, high]


def join(left, right):
    total, low, high = left
    change, lower, upper = right
    lower += total
    upper += total
    return [total + change, lower if lower < low else low, upper if upper > high else high]


def pipeline(values, width, packed, stack):
    """Maintain one definition per block. Supply only touched blocks on edits."""
    def block(i):
        if width == 1:
            return Node(str(i), "value", "1", {"x": values[i]})
        xs = values[i * width:(i + 1) * width]
        if packed:
            return Node(str(i), "packed", "1-q-" + byteorder, xs.tobytes())
        return Node(str(i), "block", "1", {"xs": xs})

    nodes = [block(i) for i in range((len(values) + width - 1) // width)]
    if len(nodes) > 1 or width == 1:
        # Session presents inputs in lexical alias order.
        digits = len(str(len(nodes) - 1))
        deps = {str(i).zfill(digits): node.name for i, node in enumerate(nodes)}
        nodes.append(Node("report", "scan" if width == 1 else "join", "1", {}, deps))
    handlers = {
        "value": lambda p, _: p["x"],
        "block": lambda p, _: scan(p["xs"]),
        "packed": lambda p, _: scan(memoryview(p).cast("q")),
        "scan": lambda _, xs: scan(xs.values()),
        "join": lambda _, xs: reduce(join, xs.values()),
    }
    db = stack.enter_context(Store(":memory:"))
    session = Session(nodes, handlers, db)
    root = nodes[-1].name

    def apply(edits):
        for i, x in edits:
            values[i] = x
        if not edits:
            dirty = ()
        elif len(edits) == len(values):
            dirty = range((len(values) + width - 1) // width)
        else:
            dirty = {i // width for i, _ in edits}
        session.apply((block(i) for i in dirty), mode="update")
        return session.output(root)

    return apply


def native(values, method):
    """Rescan, retain exact week keys or index only the current revision."""
    memo = {}
    width = 16
    count = (len(values) + width - 1) // width
    n = 1 << (count - 1).bit_length()
    tree = []

    def leaf(j):
        return scan(values[j * width:(j + 1) * width])

    def combine(i):
        tree[i] = join(tree[2 * i], tree[2 * i + 1])

    def apply(edits):
        for i, x in edits:
            values[i] = x
        if method == "direct":
            return scan(values)
        if method == "memo":
            key = values.tobytes()
            report = memo.get(key)
            if report is None:
                memo[key] = report = scan(values)
            return report.copy()
        # Avoid building an index until a small edit arrives. Drop it when
        # the number of assignments reaches the number of leaves.
        if method == "lazy" and ((not tree and not edits) or len(edits) >= count):
            tree.clear()
            return scan(values)
        if not tree or len(edits) == len(values):
            tree[:] = [[0, 0, 0]] * (2 * n)
            for j in range(count):
                tree[n + j] = leaf(j)
            for i in range(n - 1, 0, -1):
                combine(i)
        else:
            for j in {i // width for i, _ in edits}:
                i = n + j
                tree[i] = leaf(j)
                while i > 1:
                    i //= 2
                    combine(i)
        return tree[1].copy()

    return apply


def reference(start, patches):
    """Independent, ordered running balance including the empty prefix."""
    values = list(start)
    reports = []
    for edits in ((), *patches):
        for i, x in edits:
            values[i] = x
        levels = list(accumulate(values, initial=0))
        reports.append([sum(values), min(levels), max(levels)])
    return reports


def trial(method, start, patches, expected):
    with ExitStack() as stack:
        a = clock()
        packed = method.endswith("-bytes") or method == "memo"
        values = array("q", start) if packed else list(start)
        if method in WIDTHS:
            apply = pipeline(values, WIDTHS[method], packed, stack)
        else:
            apply = native(values, method)
        b = clock()
        cold = apply(())
        c = clock()
        warm = [apply(patch) for patch in patches]
        d = clock()
        if [cold, *warm] != expected:
            raise AssertionError(f"incorrect inventory report for {method}")
    return b - a, c - b, d - c, d - a


def benchmark(name, start, patches, rng):
    expected = reference(start, patches)
    results = {m: [] for m in METHODS}
    for _ in range(5):
        for method in rng.sample(METHODS, len(METHODS)):
            results[method].append(trial(method, start, patches, expected))
    if "--jsonl" in argv:
        print(dumps({"case": name, "ns": results}))
        return
    print(f"\n{name}, {len(patches)} patches, {sum(map(len, patches))} assignments")
    print("Median ms. Paired ratios use week-bytes for sessions, direct for local code.")
    print("method          setup      first       warm      total   warm x  total x")
    for method, rows in results.items():
        times = [median(col) / 1e6 for col in zip(*rows)]
        base = results["week-bytes" if method in WIDTHS else "direct"]
        ratios = [median(b[i] / r[i] for b, r in zip(base, rows)) for i in (2, 3)]
        print(f"{method:11}" + "".join(f"{t:11.4f}" for t in times)
              + "".join(f"{x:9.2f}" for x in ratios))


def main():
    if array("q").itemsize != 8:
        raise RuntimeError("packed comparison needs 64-bit signed long long")
    # Ragged groups, cancellation, repeated writes and totals beyond int64.
    top = 2 ** 63
    probes = [
        ([0], [[(0, -top), (0, top - 1)], []]),
        ([0] * 49, [[(48, -8), (47, 8)], [(47, -8), (48, 8)], [(48, 8)], [], [(47, 0), (48, 0)]]),
        ([top - 1] * 2 + [0] * (WEEK - 1), [[(WEEK, -top), (0, -top)], [(1, -top)]]),
    ]
    for data, patches in probes:
        expected = reference(data, patches)
        for method in METHODS:
            trial(method, data, patches, expected)
    rng = Random(101)
    # A morning delivery window and outbound demand for the rest of each day.
    week = [rng.randint(40, 88) if 48 <= i % 144 < 60 else -rng.randint(0, 12)
            for i in range(WEEK)]
    sparse = [[(i, week[i] + rng.choice((-13, -7, 4, 9)))]
              for i in rng.sample(range(WEEK), 96)]
    dense = [[(i, x + offset) for i, x in enumerate(week)] for offset in range(1, 9)]
    mixed = []
    for j, full in enumerate(dense):
        i, x = full[100 * j]
        mixed.extend((full, [(i, x - 11)]))
    revisit = [[(47, week[47] + 7)], [(47, week[47])]] * 48
    benchmark("Corrections", week, sparse, rng)
    benchmark("Systematic correction", week, dense, rng)
    benchmark("Alternating full and point corrections", week, mixed, rng)
    benchmark("Redo and undo", week, revisit, rng)


if __name__ == "__main__":
    main()
