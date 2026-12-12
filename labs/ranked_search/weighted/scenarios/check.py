"""Permutation, mixture, and slow reverse-scan checks for shared costs."""

from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations_with_replacement, permutations, product
from random import Random

from scenarios import Infeasible, Optimal, evaluate, solve


def _times(v, order):
    t, out = 0, [0]*len(v)
    for i in order:
        t += v[i]
        out[i] = t
    return out


def _direct(vectors, rivals, order):
    """Compute actual singleton costs with one common vector on both sides."""
    rows = []
    for v in vectors:
        c = _times(v, order)
        rows.append([max(F(x, y) for x, y in zip(c, _times(v, r))) for r in rivals])
    return tuple(map(max, zip(*rows)))


def _mixture(vectors):
    weights = range(1, len(vectors)+1)
    return tuple(sum(w*x for w, x in zip(weights, col))*F(1, sum(weights))
                 for col in zip(*vectors))


def _opt(rows, caps):
    return min((max(row) for row in rows
                if all(b is None or x <= b for x, b in zip(row, caps))), default=None)


def _family(vectors, rivals, settings):
    n = len(vectors[0])
    matrix = {}
    blend = _mixture(vectors)
    for o in permutations(range(n)):
        row = _direct(vectors, rivals, o)
        matrix[o] = row
        assert evaluate(map(iter, vectors), map(iter, rivals), iter(o)) == row
        assert all(x <= y for x, y in zip(_direct([blend], rivals, o), row))
    witnesses = {}
    count = 0
    for which, caps in settings:
        orders = tuple(rivals[j] for j in which)
        best = _opt((tuple(row[j] for j in which) for row in matrix.values()), caps)
        result = solve(map(iter, vectors), map(iter, orders), iter(caps))
        subset = tuple(sorted(result.witness))
        assert subset and len(set(subset)) == len(subset) and 0 <= subset[0] <= subset[-1] < n
        if subset not in witnesses:
            witnesses[subset] = [
                tuple(max(F(sum(v[h] for h in subset), _times(v, r)[i])
                          for v in vectors) for r in rivals) for i in subset]
        witness = [tuple(row[j] for j in which) for row in witnesses[subset]]
        assert _opt(witness, caps) == best, (vectors, orders, caps, result, best)
        if best is None:
            assert isinstance(result, Infeasible)
        else:
            assert isinstance(result, Optimal) and result.ratio == best
            assert result.order[:len(subset)] == result.witness
            assert _opt([tuple(matrix[result.order][j] for j in which)], caps) == best
        count += 1
    return count, len(matrix)


def _scan(vectors, rivals, caps):
    """Separate quadratic reverse scan using dense scenario/job deadline tables."""
    n = len(vectors[0])
    best, limits = [], []
    for v in vectors:
        columns = list(zip(*[_times(v, r) for r in rivals]))
        best.append(list(map(min, columns)))
        limits.append([min([sum(v)] + [x*b for x, b in zip(col, caps) if b is not None])
                       for col in columns])
    remain = set(range(n))
    value = F(1)
    while remain:
        totals = [sum(v[i] for i in remain) for v in vectors]
        choices = []
        for i in remain:
            if all(t <= lim[i] for t, lim in zip(totals, limits)):
                choices.append((max(F(t, d[i]) for t, d in zip(totals, best)), i))
        if not choices:
            return None
        score, i = min(choices)
        remain.remove(i)
        value = max(value, score)
    return value


def _larger(rng, n, m, k):
    vectors = [[rng.randrange(1, 50) for _ in range(n)] for _ in range(m)]
    rivals = [rng.sample(range(n), n) for _ in range(k)]
    modes = [[None]*k, [1]+[None]*(k-1),
             [1, 1]+[None]*(k-2), [2*n, 30]+[None]*(k-2)]
    for caps in modes:
        expected = _scan(vectors, rivals, caps)
        result = solve(vectors, rivals, caps)
        if expected is None:
            assert isinstance(result, Infeasible)
        else:
            assert result.ratio == expected
            assert _opt([evaluate(vectors, rivals, result.order)], caps) == expected
    print("Quadratic checks passed for jobs, scenarios, rivals", n, m, k)


def _archive_example():
    lo, hi = (1, 8, 5, 4), (11, 18, 15, 14)
    rivals = ((2, 0, 3, 1), (2, 1, 0, 3))
    shared, independent = (lo, hi), tuple(product(*zip(lo, hi)))
    a, b = solve(shared, rivals), solve(independent, rivals)
    assert a.ratio == F(58, 33) and b.ratio == F(14, 5)
    assert max(evaluate(independent, rivals, a.order)) == F(38, 13)
    assert max(evaluate(shared, rivals, b.order)) == F(9, 5)
    # No order simultaneously solves the two different models optimally.
    for o in permutations(range(4)):
        assert max(_direct(shared, rivals, o)) > a.ratio or max(_direct(independent, rivals, o)) > b.ratio
    # Every hit set for every integer shared cost, including full misses.
    for t in range(11):
        v = [x+t for x in lo]
        c = _times(v, a.order)
        solo = [_times(v, r) for r in rivals]
        for mask in range(16):
            hit = [i for i in range(4) if mask >> i & 1]
            paid = min((c[i] for i in hit), default=sum(v))
            best = min((ref[i] for i in hit for ref in solo), default=sum(v))
            assert paid <= a.ratio*best


def _boundary():
    assert solve([[], []], [[]]) == Optimal(F(1), (), ())
    assert evaluate([[]], [[], []], []) == (1, 1)
    v = [[1, 3], [11, 13]]
    o = [[0, 1], [1, 0]]
    assert solve(v, o).ratio == F(24, 13)
    assert solve(v, o, [None, 1]).ratio == 4
    assert solve(v, o, [1, F(24, 13)]).order == (0, 1)
    assert isinstance(solve(v, o, [1, F(24, 13)-F(1, 2**127)]), Infeasible)
    assert solve(v + [_mixture(v), v[0]], o).ratio == F(24, 13)
    assert solve([[1, 3], [11*2**4096, 13*2**4096]], o).ratio == F(24, 13)
    for args in [
        ([], [[0]]), ([[1]], []), ([[0]], [[0]]), ([[-1]], [[0]]),
        ([[True]], [[0]]), ([[1.0]], [[0]]), ([[1], [1, 2]], [[0]]),
        ([[1]], [[False]]), ([[1]], [[1]]), ([[1]], [[]]), ([[1, 2]], [[1, 1]]),
        (v, o, [None]), (v, o, [None]*3), (v, o, [None, True]),
        (v, o, [1.0, None]), (v, o, [F(9, 10), 1]),
    ]:
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError(args)


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("--quick", action="store_true")
    quick = arg.parse_args().quick
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    _boundary()
    _archive_example()
    counts = (0, 0)
    cap_values = [None, 1, F(3, 2), 2]
    for n in range(1, 4):
        rivals = tuple(permutations(range(n)))
        settings = list(product(product(range(len(rivals)), repeat=2), product(cap_values, repeat=2)))
        corners = list(product([1, 3], repeat=n))
        pairs = list(combinations_with_replacement(corners, 2))
        for vectors in (pairs[:2] if quick else pairs):
            counts = tuple(a+b for a, b in zip(counts, _family(vectors, rivals, settings)))

    rng = Random(50037)
    for n, cases in [(3, 20), (4, 16), (5, 8), (6, 4)]:
        for _ in range(1 if quick else cases):
            k, m = rng.randrange(2, 8), rng.randrange(1, 7)
            vectors = [[F(rng.randrange(1, 20), rng.randrange(1, 7)) for _ in range(n)]
                       for _ in range(m)]
            rivals = [rng.sample(range(n), n) for _ in range(k)]
            all_ids = tuple(range(k))
            settings = [(all_ids, (None,)*k), (all_ids, (1,)+(None,)*(k-1))]
            for _ in range(6):
                settings.append((all_ids, tuple(rng.choice(cap_values+[5, 10, 20]) for _ in rivals)))
            counts = tuple(a+b for a, b in zip(counts, _family(vectors, rivals, settings)))
    print("Optimization decisions and candidate permutations passed", *counts)
    _larger(rng, 16 if quick else 125, 4, 24)
    _larger(rng, 12 if quick else 80, 27, 3)


if __name__ == "__main__":
    main()
