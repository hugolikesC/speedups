"""Differential tests for committed reports and a travel certificate experiment."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def distances(rows):
    """Bellman-Ford by hop count, with the depot fixed at zero."""
    n = len(rows)
    ceiling = 1 + sum(row[0] for row in rows)
    d = [0] + [ceiling] * (n - 1)
    for _ in range(n - 1):
        next_d = d.copy()
        for i in range(1, n):
            a, b, c = rows[i]
            next_d[i] = min(d[i], a + d[i - 1], b + d[(i + 1) % n],
                            c + d[(i - 3) % n])
        if next_d == d:
            break
        d = next_d
    return tuple(d)


def profile(rows):
    # Walk the farthest point of maximum slope from each new support.
    result = []
    i = 0
    while i < len(rows):
        result.append((i, rows[i]))
        best = i + 1
        for j in range(i + 2, len(rows)):
            if (rows[j] - rows[i]) * (best - i) >= (rows[best] - rows[i]) * (j - i):
                best = j
        i = best
    return tuple(result)


def wrap(rows):
    words = [b"x" * width for width in rows]
    i = 0
    ends = []
    while i < len(rows):
        j = i + 1
        while j < len(rows) and len(b" ".join(words[i:j + 1])) <= 72:
            j += 1
        ends.append(j)
        i = j
    return tuple(ends)


def rank(rows):
    out = [None] * len(rows)
    for i, priority in enumerate(rows):
        position = sum((v, j) < (priority, i) for j, v in enumerate(rows))
        out[position] = i
    return tuple(out)


def reference(payload):
    kind, initial, batches = payload
    solve = {"travel": distances, "profile": profile, "wrap": wrap, "rank": rank}[kind]
    rows = list(initial)
    result = [solve(rows)]
    for edits in batches:
        for index, row in edits:
            rows[index] = row
        result.append(solve(rows))
    return tuple(result)


def guarded(payload):
    """Try preserving all old tight edges, with a plain oracle on rejection."""
    _, initial, batches = payload
    rows = list(initial)
    n = len(rows)
    d = distances(rows)
    result = [d]
    tests = accepted = 0
    for edits in batches:
        final = {i % n: row for i, row in edits}
        keep = True
        for i, new in final.items():
            old = rows[i]
            rows[i] = new
            if not i or not keep:
                continue
            for shift, was, now in zip((-1, 1, -3), old, new):
                if was == now:
                    continue
                tests += 1
                threshold = d[i] - d[(i + shift) % n]
                if now < threshold or was == threshold:
                    keep = False
                    break
        if keep:
            accepted += 1
        else:
            d = distances(rows)
        result.append(d)
    return tuple(result), accepted, tests


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected))
    return type(actual) is int and actual == expected


def compare(name, payload, actual, expected):
    if exact(actual, expected):
        return
    # Keep the original input and identify the first differing committed row.
    if type(actual) is tuple:
        for k, (a, b) in enumerate(zip(actual, expected)):
            if not exact(a, b):
                kind, initial, batches = payload
                raise AssertionError((name, "first differing report", k, a, b,
                                      (kind, initial, batches[:k]), "full input", payload))
    raise AssertionError((name, "history shape", actual, expected, payload))


def binary_rings():
    # Every possible graph with binary costs outside the depot, both
    # cold and on a walk changing just one edge per transition.
    for n in range(1, 6):
        initial = ((0, 0, 0),) * n
        rows = list(initial)
        changes = []
        for step in range(1 << (3 * (n - 1))):
            if step:
                bit = (step & -step).bit_length() - 1
                i, mode = divmod(bit, 3)
                i += 1
                v = list(rows[i])
                v[mode] ^= 1
                rows[i] = tuple(v)
                index = i - n if step % 2 else i
                changes.append(((index, rows[i]),))
            yield "travel", tuple(rows), ()
        yield "travel", initial, tuple(changes)


def other_cases():
    # Strictly cheapest route 1, 5, 2, 6, 3, 0 uses both wrapped express edges.
    fare = (20, 20, 1)
    yield "travel", (fare,) * 7, (
        ((-7, (1, 1, 1)),), ((1, (20, 20, 9)), (-6, fare)),
        ((2, (20, 20, 50)),), ((1, (20, 1, 20)), (2, fare)),
        ((1, fare),) * 8, ())
    huge = 1 << 110
    yield "travel", ((huge, huge + 4, huge - 1),) * 17, (
        ((1, (3, huge, 0)),), ((2, (0, huge, 2)), (9, (0, 0, 0))),
        ((-1, (0, 0, 0)), (-17, (0, 0, 0))), ())
    # A cheap alternative added in one batch must be visible later.
    yield "travel", ((0, 0, 0), (2, 20, 20), (1, 20, 20), (1, 20, 20)), (
        ((-3, (2, 15, 20)), (1, (2, 7, 20))), ((1, (20, 7, 20)),),
        ((2, (1, 1, 20)), (-1, (1, 1, 20))), ())
    for kind in ("profile", "rank", "wrap"):
        yield kind, (), ((), ())
    for row_type, alphabet in (("profile", (-2, 0, 2)), ("wrap", (1, 35, 36, 72)),
                               ("rank", (-1, 0, 1))):
        states = list(product(alphabet, repeat=4))
        edits = tuple(tuple((i if i % 2 else i - 4, y) for i, (x, y) in
                            enumerate(zip(a, b)) if x != y)
                      for a, b in zip(states, states[1:]))
        yield row_type, states[0], edits

    ridge = tuple(-(i - 32) ** 2 for i in range(64))
    yield "profile", ridge, (
        ((1, -huge), (3, -huge), (32, 1), (-1, -huge)),
        ((-64, -huge), (20, 20), (21, -huge), (20, ridge[20])),
        ((15, huge), (42, huge), (16, huge), (-49, -huge)),
        tuple((i, 0) for i in range(9)), ())
    words = (1,) * 72 + (72,) + (35, 36) * 15
    yield "wrap", words, (
        ((0, 72), (36, 72), (72, 1)), ((1, 72), (-102, 1)),
        ((72, 72), (73, 1), (75, 72), (-1, 37)),
        tuple((i, 72) for i in range(15)), ())
    yield "rank", (0,) * 64, (
        ((0, 1), (-1, -1), (5, -1), (-59, 0)),
        tuple((i, -huge) for i in range(20, 25)),
        tuple((i, 0) for i in range(20, 25)) + ((-64, 0), (63, 0), (-1, 0)),
        tuple((i, 10 - i) for i in range(9)), ())


def cycle():
    # The old distances still satisfy the minimum equations after the
    # increase, but the former free round trip has lost its cheap exit.
    rows = ((0, 0, 0), (2, 0, 20), (0, 20, 20)) + ((20, 20, 20),) * 4
    return "travel", rows, (((-6, (9, 0, 20)),),)


def plateau(backward=0):
    rows = ((0, 0, 0), (7, 11, 13)) + ((backward, 11, 13),) * 126
    edits = []
    for k in range(32):
        i = 2 + k % 8
        fare = 12 - (k // 8) % 2
        edits.append(((i if k % 2 else i - len(rows), (backward, fare, 13)),))
    return "travel", rows, tuple(edits)


def budget_pair():
    # Change exactly three, four or five suffix labels around the local
    # write budget of four. Both instances have identical optimal paths.
    base = (4, 1000, 1000)
    initial = (base,) * 64
    batches = []
    for length in (3, 4, 5):
        batches.append(((-length, (5, 1000, 1000)),))
        batches.append(((64 - length, base),))
    batches = tuple(batches)
    potential = (0, -4) * 32

    def shift(i, row):
        return tuple(cost + potential[i] - potential[(i + step) % 64]
                     for cost, step in zip(row, (-1, 1, -3)))

    other = tuple(shift(i, row) for i, row in enumerate(initial))
    edits = tuple(tuple((i, shift(i, row)) for i, row in batch) for batch in batches)
    return ("travel", initial, batches), ("travel", other, edits), potential


def versions(history):
    seen = []
    for report in history:
        if all(report is not other for other in seen):
            seen.append(report)
    return len(seen)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and improved source files, in order.")
    direct = load("reviewed_trial", sys.argv[1]).direct
    improved = load("reviewed_repair", sys.argv[2]).improved
    saved = []
    counts = {}

    def check(payload, retain=False):
        expected = reference(payload)
        original = direct(payload)
        candidate = improved(payload)
        compare("direct", payload, original, expected)
        compare("improved", payload, candidate, expected)
        k = payload[0]
        jobs, outputs = counts.get(k, (0, 0))
        counts[k] = jobs + 1, outputs + len(expected)
        if retain:
            saved.append((payload, expected, original, candidate))
        if k == "travel":
            guarded_history, accepted, tests = guarded(payload)
            compare("guard", payload, guarded_history, expected)
            return candidate, guarded_history, accepted, tests

    for payload in binary_rings():
        check(payload, bool(payload[2]))
    for payload in other_cases():
        check(payload, True)

    first, second, potential = budget_pair()
    a = check(first, True)[0]
    b = check(second, True)[0]
    assert all(tuple(x + p for x, p in zip(old, potential)) == new
               for old, new in zip(a, b))
    print("potential shift, changed labels per commit",
          [sum(u != v for u, v in zip(x, y)) for x, y in zip(a, a[1:])])

    candidate, _, accepted, _ = check(cycle(), True)
    assert candidate[0][1:3] == (2, 2) and candidate[1][1:3] == (9, 9)
    assert accepted == 0
    print("zero-cost cycle, distances", candidate[0][1:3], "to", candidate[1][1:3])

    candidate, kept, accepted, tests = check(plateau(), True)
    assert all(report == (0,) + (7,) * 127 for report in candidate)
    assert accepted == tests == 32
    print("plateau, equal reports", len(candidate), "distinct improved tuples",
          versions(candidate), "distinct guarded tuples", versions(kept),
          "changed edges tested", tests)

    control = check(plateau(1), True)[0]
    assert all(report == control[0] for report in control)
    print("positive backward cost, equal reports", len(control),
          "distinct improved tuples", versions(control))

    # Re-read earlier histories after more calls on unrelated data.
    check(("travel", ((1, 1, 1),), (((-1, (2, 2, 2)),),)))
    for payload, expected, original, candidate in saved:
        compare("saved direct", payload, original, expected)
        compare("saved improved", payload, candidate, expected)
    for kind in sorted(counts):
        print(kind, "jobs", counts[kind][0], "reports", counts[kind][1])
    print("retained history pairs rechecked", len(saved))


if __name__ == "__main__":
    main()
