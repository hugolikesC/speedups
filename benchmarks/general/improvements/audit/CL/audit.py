"""Independent exact checks and an alternative for sparsely rejected queues."""

import importlib.util
from itertools import product
import sys


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _one(kind, data, q):
    if kind == "queue":
        # Track unused capacity, keeping service even if admission fails.
        space = q
        rejected = []
        for i, (served, size) in enumerate(data):
            space = min(q, space + served)
            if size > space:
                rejected.append(i)
            else:
                space -= size
        return q - space, tuple(rejected)
    if kind == "layout":
        ends = []
        j = 0
        while j < len(data):
            remaining = q - data[j]
            j += 1
            while j < len(data) and data[j] <= remaining:
                remaining -= data[j]
                j += 1
            ends.append(j)
        return tuple(ends)
    if kind == "trail":
        kept = [0] if data else []
        last = len(data) - 1
        while kept and kept[-1] < last:
            x, y = data[kept[-1]]
            successor = next((j for j in range(kept[-1] + 1, last)
                              if (data[j][0] - x)**2 + (data[j][1] - y)**2 > q), last)
            kept.append(successor)
        return tuple(kept)
    raise ValueError(kind)


def reference(payload):
    kind, data, queries = payload
    return tuple(_one(kind, data, q) for q in queries)


def _combine(left, right):
    # With all arrivals accepted, final load and peak including the input
    # are max(x + d, b) and max(x + h, c), respectively.
    dl, bl, hl, cl = left
    dr, br, hr, cr = right
    return (dl + dr, max(bl + dr, br), max(hl, dl + hr), max(cl, bl + hr, cr))


def guarded_queue(events, queries):
    """Skip a whole tree node only when its exact unlimited peak fits."""
    if not queries:
        return (), (0, 0)
    if not events:
        return ((0, ()),) * len(queries), (0, 0)
    width = 1 << (len(events) - 1).bit_length()
    tree = [(0, 0, 0, 0)] * (2 * width)
    for i, (service, arrival) in enumerate(events):
        delta = arrival - service
        tree[width + i] = delta, arrival, max(0, delta), arrival
    for i in range(width - 1, 0, -1):
        tree[i] = _combine(tree[2 * i], tree[2 * i + 1])

    answers = {}
    probes = 0
    for q in queries:
        if q in answers:
            continue
        load = 0
        dropped = []
        stack = [1]
        while stack:
            i = stack.pop()
            probes += 1
            d, b, h, c = tree[i]
            if load + h <= q and c <= q:
                load = max(load + d, b)
            elif i < width:
                # Evaluate the left child before checking the right child's input.
                stack.append(2 * i + 1)
                stack.append(2 * i)
            else:
                index = i - width
                dropped.append(index)
                load = max(0, load - events[index][0])
        answers[q] = load, tuple(dropped)
    return tuple(answers[q] for q in queries), (2 * width - 1, probes)


def _equal(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(_equal(a, b) for a, b in zip(x, y))
    return x == y


def _check_equal(name, actual, expected, payload):
    if not _equal(actual, expected):
        raise AssertionError((name, payload, "expected", expected, "actual", actual))


def _small():
    for n in range(6):
        for boxes in product((1, 2, 4), repeat=n):
            upper = sum(boxes) + 1
            yield "layout", boxes, tuple(range(upper, -1, -1)) + (0, upper)
            yield "layout", boxes, (0, upper, upper // 2, 0)
    for n in range(7):
        for points in product(((0, 0), (1, 0), (-1, 1)), repeat=n):
            yield "trail", points, (5, 0, 3, 1, 6, 4, 2, 1)
            yield "trail", points, (6, 0, 6)
    alphabet = ((0, 0), (0, 1), (0, 3), (1, 2), (2, 0), (2, 2), (3, 1))
    for n in range(5):
        for events in product(alphabet, repeat=n):
            # Include service equal to and larger than the maximum capacity.
            yield "queue", events, (2, 0, 1, 2)
            yield "queue", events, (0, 5, 1, 4, 3, 2, 6, 0)


def _edges():
    large = 10**60
    for kind, datum in (("layout", 1), ("queue", (1, 1)), ("trail", (7, -4))):
        yield kind, (), ()
        yield kind, (datum,), ()
        yield kind, (), (0, large, 0)
        yield kind, (datum,), (1, 1, 1)
    yield "layout", (large, 1, large + 1, 1), (large, large - 1, 2 * large + 3, 0, large + 1)
    yield "layout", tuple(range(40, 0, -1)), (0, 1, 60, 79, 400, 820, 819, 0)
    yield "trail", ((0, 0),) * 40, (1, 0, large)
    yield "trail", tuple((i * i, 0) for i in range(32, -1, -1)), (0, 3969, 2, 1, 4000)
    yield "trail", ((-large, 0), (large, 1), (-large, 0)), (4 * large**2 + 1, 4 * large**2)
    yield "queue", ((0, 1), (1, 0), (0, 0), (0, 2)), (0, 0)
    yield "queue", tuple((0, k) for k in range(80, 0, -1)), (80, 0, 1, 51, 80)
    yield "queue", ((0, large), (1, 1), (large, 2), (0, 0)), (large - 1, large, 0, large + 1)


def _bursts(m):
    # Two declining bursts. Every admission would increase a busy queue by one.
    events = tuple((s, s + 1) for s in range(m, 0, -1)) * 2
    queries = tuple(range(3 * m, 2 * m - 1, -1))
    return "queue", events, queries


def main(trial_path, improved_path):
    trial = _load("original", trial_path)
    candidate = _load("candidate", improved_path)
    held = []
    counts = dict(layout=0, trail=0, queue=0)

    def check(payload, retain=False):
        kind, data, queries = payload
        expected = reference(payload)
        direct = trial.direct(payload)
        improved = candidate.improved(payload)
        _check_equal("direct", direct, expected, payload)
        _check_equal("improved", improved, expected, payload)
        stats = None
        if kind == "queue":
            guarded, stats = guarded_queue(data, queries)
            _check_equal("guarded", guarded, expected, payload)
        if retain:
            held.append((payload, expected, direct, improved))
        counts[kind] += 1
        return improved, stats

    for case in _edges():
        check(case, retain=True)
    for case in _small():
        check(case)

    # A new, larger capacity can invalidate every global reset certificate.
    # Existing requests must keep their answers even when segment boundaries move.
    pieces = (((0, 2), (0, 1)), ((1, 1), (0, 3)), ((0, 4), (1, 2)), ((0, 0),))
    queries = (3, 0, 2, 1, 3)
    for a, b, c in product(pieces, repeat=3):
        events = a + ((3, 2),) + b + ((4, 0),) + c
        case = "queue", events, queries
        small, _ = check(case)
        larger, _ = check(("queue", events, (10**40,) + queries + (4,)))
        _check_equal("added capacities", larger[1:-1], small, case)

    for m in (1, 2, 4, 8, 16, 32, 64, 128, 256):
        case = _bursts(m)
        result, (nodes, probes) = check(case, retain=True)
        expected = tuple((3 * m, ()) if q == 3 * m else (q - 1, (q - m,)) for q in case[2])
        _check_equal("burst formula", result, expected, case)
        height = (2 * m).bit_length() - 1
        assert nodes == 4 * m - 1 and probes == 1 + m * (2 * height + 1)
        # The candidate starts after the single previous rejection.
        visits = 2 * m + sum(2 * m - row[1][0] - 1 for row in result if row[1])
        assert visits == 2 * m + m * (m - 1) // 2
        if m >= 64:
            print("burst", m, "inferred event visits", visits, "tree nodes", nodes,
                  "probes", probes, "rejected leaves", m)

    # A counterexample to unconditional use of the tree.
    case = "queue", ((0, 129),) * 128, tuple(range(129))
    result, (nodes, probes) = check(case, retain=True)
    assert nodes == 255 and probes == nodes * 129
    assert all(row == (0, tuple(range(128))) for row in result)
    print("all reject, inferred event visits", 128, "tree nodes", nodes, "probes", probes)

    for case, saved, direct, improved in reversed(held):
        _check_equal("saved direct", direct, saved, case)
        _check_equal("saved improved", improved, saved, case)
        _check_equal("replay", candidate.improved(case), saved, case)
    print("passed", sum(counts.values()), counts, "retained batches", len(held))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original module and the proposed module.")
    main(*sys.argv[1:])
