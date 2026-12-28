"""Independent finite checks of the local proofs and the public update path."""

from itertools import product
from random import Random

from experiment import (RANK, TRIP, WRAP, WIDTH, apply, measure, neighbors,
                        lines, ranking, revise, routes, scenarios, wrapping)


def certifies(spec, rows, old, edits):
    return all(spec[1](rows, old, edits, i, x) for i, x in edits.items())


def tiny_reference(spec, rows):
    """Independently check each small baseline before comparing revisions."""
    n = len(rows)
    if spec is RANK:
        keys = [(value, i) for i, value in enumerate(rows)]
        order = [None] * n
        for i, key in enumerate(keys):
            order[sum(x < key for x in keys)] = i
        return tuple(order)
    if spec is WRAP:
        # The greedy solution is the lexicographically latest legal partition.
        candidates = []
        for choices in product((0, 1), repeat=n - 1):
            cuts = (0,) + tuple(i for i, b in enumerate(choices, 1) if b) + (n,)
            if all(sum(rows[a:b]) + b - a - 1 <= WIDTH
                   for a, b in zip(cuts, cuts[1:])):
                candidates.append(cuts[1:])
        return max(candidates)
    # Repeated edge relaxation. A simple shortest path uses at most n-1 links.
    limit = sum(r[0] for r in rows) + 1
    d = [0] + [limit] * (n - 1)
    for _ in range(n - 1):
        before = d.copy()
        for i in range(1, n):
            a, b, c = rows[i]
            d[i] = min(before[i], a + before[i - 1],
                       b + before[(i + 1) % n], c + before[(i - 3) % n])
    return tuple(d)


def exhaustive(spec, alphabet, size, *, complete=True):
    # Bypass the cost gate when checking the mathematics at tiny sizes.
    snapshots = [(r, spec[0](r)) for r in product(alphabet, repeat=size)]
    for rows, old in snapshots:
        assert old == tiny_reference(spec, rows)
        for after, expected in snapshots:
            edits = {i: y for i, y in enumerate(after) if rows[i] != y}
            accepted = certifies(spec, rows, old, edits)
            assert not accepted or old == expected
            if complete:
                assert accepted == (old == expected)
    return len(snapshots) ** 2


def agreement(spec, rows, old, edits):
    updated = rows.copy()
    apply(updated, edits)
    expected = spec[0](updated)
    accepted = certifies(spec, rows, old, edits)
    assert not accepted or old == expected
    if spec is not TRIP or all(min(r) > 0 for r in edits.values()):
        assert accepted == (old == expected)
    got = revise(rows, old, edits, *spec)
    assert got == expected and rows == updated and type(got) is tuple
    assert all(type(v) is int for v in got)
    if accepted and 2 * len(edits) * spec[2](len(rows)) <= len(rows):
        assert got is old
    return got


def counterexamples():
    # Each single change is safe. Their combination reverses a stable tie.
    rows = [20, 10] + list(range(30, 1052))
    old = ranking(rows)
    assert all(neighbors(rows, old, {i: 15}, i, 15) for i in (0, 1))
    assert agreement(RANK, rows, old, {0: 15, 1: 15})[:2] == (0, 1)

    # Two reductions together pull the third word onto the first line.
    rows = [35, 35, 2] + [7] * 1021
    old = wrapping(rows)
    assert lines(rows, old, {0: 34}, 0, 34) and lines(rows, old, {2: 1}, 2, 1)
    assert old[0] == 2 and agreement(WRAP, rows, old, {2: 1, 0: 34})[0] == 3
    rows = [70, 2] + [72] * 1022
    assert agreement(WRAP, rows, wrapping(rows), {1: 1})[0] == 2

    # Negative indices can be valid list positions but alias another key.
    rows = [7] * 1024
    changed = revise(rows, wrapping(rows), {-1: 72}, *WRAP)
    assert changed == wrapping(rows)
    changed = revise(rows, changed, {1023: 72, -1: 7}, *WRAP)
    assert changed == wrapping(rows)

    # A new zero-cost cycle supports the old equalities but raises true costs.
    rows = [(1, 1, 1)] * 20
    rows[1] = (2, 1, 1)
    old = routes(rows)
    cycle = {1: (8, 0, 8), 2: (0, 8, 8)}
    for i, (a, b, c) in cycle.items():
        assert old[i] == min(a + old[i - 1], b + old[i + 1], c + old[i - 3])
    assert not certifies(TRIP, rows, old, cycle)
    fixed = revise(rows, old, cycle, *TRIP)
    assert fixed == routes(rows) and old[1:3] == (2, 2) and fixed[1:3] == (8, 8)

    # Zero travel to the depot is certifiable. A zero-only indirect step can
    # be safe too, but the local check deliberately declines it.
    rows = [(0, 5, 16)] * 20
    old = routes(rows)
    assert revise(rows, old, {1: (0, 6, 16)}, *TRIP) is old
    other = revise(rows, old, {2: (0, 6, 16)}, *TRIP)
    assert other == old and other is not old


def traces():
    for name, spec, rows, tests in scenarios():
        for label, batches in tests:
            direct, base = measure(spec, rows, batches, False)
            checked, cost = measure(spec, rows, batches, True)
            assert direct == checked and cost["writes"] == base["writes"]
            assert cost["solves"] + cost["hits"] == len(batches) + 1
            assert cost["hits"] == {"pair": 1, "mixed": 2}.get(label, 0)
            assert cost["declined"] == int(label == "dense")
            current = rows.copy()
            for prior, patch, expected in zip(direct, batches, direct[1:]):
                assert all(current[i] != value for i, value in patch.items())
                got = agreement(spec, current, prior, patch)
                assert got == expected
                if label == "dense":
                    assert prior == got
            if name == "trip" and label == "pair":
                dist = direct[0]
                assert dist == direct[1]
                for source, winner in ((rows, 0), (current, 2)):
                    alternatives = [v + dist[j] for v, j in zip(source[8], (7, 9, 5))]
                    assert alternatives.index(min(alternatives)) == winner


def late_failure():
    rows = [(4, 5, 16)] * 1024
    changes = {i: (4, 5, 17) for i in range(100, 201)}
    changes[80] = (3, 5, 16)
    output, cost = measure(TRIP, rows, [changes], True)
    assert output[0] != output[1] and cost["guard"] == 510
    assert cost["fresh"] == 6144 and cost["checks"] == 102
    harmless = {i: (4, 5, 17) for i in range(100, 203)}
    output, cost = measure(TRIP, rows, [harmless], True)
    assert output[0] == output[1] and cost["declined"] == 1 and cost["guard"] == 0
    print("late failure passed, 102 checks with 510 probes plus 3,072 fresh reads")


def varied(seed):
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    for spec, draw in (
        (RANK, lambda: pick(50)),
        (WRAP, lambda: 1 + pick(WIDTH)),
        (TRIP, lambda: tuple(pick(24) for _ in range(3))),
    ):
        rows = [draw() for _ in range(1024)]
        old = spec[0](rows)
        for step in range(48):
            patches = {pick(len(rows)): draw() for _ in range(step % 6)}
            old = agreement(spec, rows, old, patches)


if __name__ == "__main__":
    count = exhaustive(RANK, (0, 1, 2), 4)
    count += exhaustive(WRAP, (1, 2, 35, 70), 4)
    count += exhaustive(TRIP, ((2, 3, 5), (4, 1, 2)), 5)
    count += exhaustive(TRIP, ((0, 3, 4), (3, 0, 5), (2, 4, 1)), 5, complete=False)
    counterexamples()
    traces()
    late_failure()
    for seed in (1, 2):
        varied(seed)
    print(f"{count} finite snapshot pairs and 288 additional revisions passed")
