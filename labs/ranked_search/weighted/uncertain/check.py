"""Independent box-vertex and permutation checks for the fixed-order solver."""

from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import permutations, product
from math import lcm
from random import Random

import box


def _vertices(lo, hi):
    # Use integral units so the innermost comparisons need only products.
    q = lcm(*(x.denominator for x in (*lo, *hi)))
    choices = [(int(q*a),) if a == b else (int(q*a), int(q*b)) for a, b in zip(lo, hi)]
    return tuple(product(*choices))


def _completion(p, order):
    work = 0
    c = [0]*len(p)
    for i in order:
        work += p[i]
        c[i] = work
    return c


def _ratios(vertices, rivals, candidates):
    """Directly maximize realized completion ratios, never combining corners."""
    n, k = len(candidates), len(rivals)
    num = [[1]*k for _ in range(n)]
    den = [[1]*k for _ in range(n)]
    for p in vertices:
        references = [_completion(p, r) for r in rivals]
        for j, order in enumerate(candidates):
            times = _completion(p, order)
            for r, ref in enumerate(references):
                a, b = num[j][r], den[j][r]
                for u, v in zip(times, ref):
                    if u*b > v*a:
                        a, b = u, v
                num[j][r], den[j][r] = a, b
    return [tuple(F(a, b) for a, b in zip(x, y)) for x, y in zip(num, den)]


def _best(rows, caps):
    return min((max(row) for row in rows
                if all(cap is None or value <= cap for value, cap in zip(row, caps))), default=None)


def _last_job_rows(vertices, rivals, subset):
    # If i is last among this subset, its actual cost contains this entire set.
    refs = [(_completion(p, r), sum(p[i] for i in subset)) for r in rivals for p in vertices]
    m = len(vertices)
    return [tuple(max(F(work, c[i]) for c, work in refs[j:j+m])
                  for j in range(0, len(refs), m)) for i in subset]


def _check_family(lo, hi, rivals, settings):
    """Test every candidate against every rival, then many cap selections."""
    vertices = _vertices(lo, hi)
    candidates = tuple(permutations(range(len(lo))))
    matrix = _ratios(vertices, rivals, candidates)
    lookup = dict(zip(candidates, matrix))
    for order, row in lookup.items():
        assert box.evaluate(iter(lo), iter(hi), map(iter, rivals), iter(order)) == row
    certificates = {}
    count = 0
    for selection, caps in settings:
        orders = tuple(rivals[r] for r in selection)
        rows = [tuple(row[r] for r in selection) for row in matrix]
        best = _best(rows, caps)
        answer = box.solve(iter(lo), iter(hi), map(iter, orders), iter(caps))
        ids = tuple(sorted(answer.witness))
        assert ids and len(set(ids)) == len(ids) and all(0 <= i < len(lo) for i in ids)
        if ids not in certificates:
            certificates[ids] = _last_job_rows(vertices, rivals, ids)
        witness = [tuple(row[r] for r in selection) for row in certificates[ids]]
        assert _best(witness, caps) == best, (lo, hi, orders, caps, answer, best)
        if best is None:
            assert isinstance(answer, box.Infeasible)
        else:
            assert isinstance(answer, box.Optimal) and answer.ratio == best
            assert answer.order[:len(ids)] == answer.witness
            achieved = tuple(lookup[answer.order][r] for r in selection)
            assert _best([achieved], caps) == best
        count += 1
    return count, len(candidates), len(vertices)*len(candidates)*len(rivals)


def _hit_sets():
    # Include interior realizations and all hit sets, including a full miss.
    lo, hi = [1, 2, 3], [4, 5, 8]
    orders = tuple(permutations(range(3)))
    masks = [tuple(i for i in range(3) if m >> i & 1) for m in range(8)]
    samples = [(2*a, a+b, 2*b) for a, b in zip(lo, hi)]
    worst = [[F(1)]*len(orders) for _ in orders]
    for actual in product(*samples):
        times = [_completion(actual, o) for o in orders]
        for hit in masks:
            costs = [min((c[i] for i in hit), default=sum(actual)) for c in times]
            for j, a in enumerate(costs):
                for r, b in enumerate(costs):
                    worst[j][r] = max(worst[j][r], F(a, b))
    for o, row in zip(orders, worst):
        assert box.evaluate(lo, hi, orders, o) == tuple(row)


def boundary():
    assert box.solve([], [], [[]]) == box.Optimal(F(1), (), ())
    assert box.evaluate([], [], [[], []], []) == (1, 1)
    lo, hi, orders = [2, 1], [4, 11], [[0, 1], [1, 0]]
    assert box.solve(lo, hi, orders).order == (0, 1)
    assert box.solve(lo, lo, orders).order == (1, 0)
    assert box.evaluate(lo, hi, orders, [0, 1]) == (1, 5)
    assert box.evaluate(lo, hi, orders, [1, 0]) == (F(13, 2), 1)
    assert box.solve(lo, hi, orders, [F(13, 2), 4]).ratio == F(13, 2)
    eps = F(1, 2**127)
    for caps in [[F(13, 2)-eps, 4], [4, 5-eps], [1, 1]]:
        assert isinstance(box.solve(lo, hi, orders, caps), box.Infeasible)
    assert box.solve(lo, hi, orders, [4, 5]).ratio == 5
    # Coupled costs cancel on every common prefix, even for a very wide box.
    large = 2**4096+1
    assert box.solve([1, 1], [large, large], [orders[0]]).ratio == 1
    assert box.solve([1, 1], [large, large], orders).ratio == large+1
    settings = [((0, 1), (None, None)), ((0, 1), (F(3, 2), 7))]
    _check_family([F(2, 3), 2], [F(9, 4), large], orders, settings)
    for args in [
        ([1], [1], []), ([1], [1], [[]]), ([1], [1], [[1]]),
        ([1], [1], [[False]]), ([1, 2], [2, 2], [[0, 0]]),
        ([0], [2], [[0]]), ([-1], [2], [[0]]), ([2], [1], [[0]]),
        ([True], [2], [[0]]), ([1.0], [2], [[0]]), ([1], [True], [[0]]),
        ([1], [1.0], [[0]]), ([1], [], [[0]]), ([], [1], [[]]),
        ([1], [1], [[0]], []), ([1], [1], [[0]], [None, None]),
        ([1], [1], [[0]], [True]), ([1], [1], [[0]], [1.0]),
        ([1], [1], [[0]], [F(9, 10)]),
    ]:
        try:
            box.solve(*args)
        except ValueError:
            continue
        raise AssertionError(args)


def _large(rng, n, k):
    """Count the heap operations and force one order with a cap of one."""
    lo = [rng.randrange(1, 101) for _ in range(n)]
    hi = [v+rng.randrange(31) for v in lo]
    orders = [rng.sample(range(n), n) for _ in range(k)]
    caps = [1]+[None]*(k-1)
    builds = pops = pushes = 0
    heapify, heappop, heappush = box.heapify, box.heappop, box.heappush

    def build(h):
        nonlocal builds
        builds += 1
        assert len(h) <= k
        heapify(h)

    def pop(h):
        nonlocal pops
        pops += 1
        return heappop(h)

    def push(h, entry):
        nonlocal pushes
        pushes += 1
        assert len(h) < k
        heappush(h, entry)

    try:
        box.heapify, box.heappop, box.heappush = build, pop, push
        answer = box.solve(lo, hi, orders, caps)
    finally:
        box.heapify, box.heappop, box.heappush = heapify, heappop, heappush
    assert list(answer.order) == orders[0]
    assert answer.ratio == max(box.evaluate(lo, hi, orders, answer.order))
    assert builds == n and pops == n*k and pushes <= n*(k-1)
    print(f"{n} jobs, {k} orders, {builds} heap builds, {pops} releases, {pushes} pushes")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    boundary()
    _hit_sets()
    totals = (0, 0, 0)
    intervals = [(1, 1), (1, 2), (2, 4)]
    cap_values = (None, 1, F(3, 2), 2)
    for n in range(1, 4):
        rivals = tuple(permutations(range(n)))
        settings = list(product(product(range(len(rivals)), repeat=2), product(cap_values, repeat=2)))
        for cells in product(intervals[:1] if args.quick else intervals, repeat=n):
            lo, hi = zip(*cells)
            result = _check_family(lo, hi, rivals, settings)
            totals = tuple(a+b for a, b in zip(totals, result))

    rng = Random(71169)
    for n, count in [(3, 12), (4, 32), (5, 16), (6, 5)]:
        for _ in range(1 if args.quick else count):
            k = rng.randrange(2, 8)
            lo = [F(rng.randrange(1, 10), rng.randrange(1, 5)) for _ in range(n)]
            hi = [x+F(rng.randrange(12), rng.randrange(1, 5)) for x in lo]
            rivals = [rng.sample(range(n), n) for _ in range(k)]
            selection = tuple(range(k))
            settings = [(selection, (None,)*k), (selection, (1,)+(None,)*(k-1))]
            for _ in range(6):
                caps = tuple(rng.choice((*cap_values, 4, 9, 16, 40)) for _ in range(k))
                settings.append((selection, caps))
            result = _check_family(lo, hi, rivals, settings)
            totals = tuple(a+b for a, b in zip(totals, result))

    print("Optima or infeasibilities, candidate orders, realized candidate/rival pairs", *totals)
    _large(rng, 80 if args.quick else 2000, 16)
    _large(rng, 30 if args.quick else 500, 80)


if __name__ == "__main__":
    main()
