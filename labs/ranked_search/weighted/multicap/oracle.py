"""Independent factorial-size checks. Only for very small instances."""

from fractions import Fraction
from itertools import permutations
from math import gcd


def completions(costs, order):
    """Cumulative work for each job ID in this permutation."""
    work = 0
    values = [0]*len(costs)
    for i in order:
        work += costs[i]
        values[i] = work
    return tuple(values)


def reference(costs, orders, caps, limits):
    """Make each solo completion vector explicitly before applying limits."""
    solo = [completions(costs, o) for o in orders]
    best = tuple(map(min, zip(*solo)))
    bounds = []
    for i in range(len(costs)):
        options = [sum(costs)]
        if limits is not None and limits[i] is not None:
            options.append(limits[i])
        if caps is not None:
            options.extend(cap*c[i] for c, cap in zip(solo, caps) if cap is not None)
        bounds.append(Fraction(min(options)))
    return best, tuple(bounds)


def _simplex(matrix, rhs):
    """Maximize sum(y) over y >= 0, matrix*y <= rhs. Return exact objective.

    Nonnegative RHS gives an initial slack basis. Use Bland's pivot rule,
    keeping integer rows via positive scaling. Check both the optimal point
    and a matching dual bound against the original matrix.
    """
    n, m = len(matrix), len(matrix[0])
    rows = [row + [int(i == j) for j in range(n)] + [0, rhs[i]]
            for i, row in enumerate(matrix)]
    rows.append([-1]*m + [0]*n + [1, 0])
    basis = list(range(m, m+n))
    while True:
        j = next((j for j in range(m+n) if rows[-1][j] < 0), None)
        if j is None:
            break
        _, _, k = min((Fraction(r[-1], r[j]), basis[i], i)
                      for i, r in enumerate(rows[:-1]) if r[j] > 0)
        basis[k] = j
        pivot = rows[k]
        for i, row in enumerate(rows):
            if i == k or not row[j]:
                continue
            h = gcd(pivot[j], row[j])
            a, b = pivot[j]//h, row[j]//h
            updated = [a*x-b*y for x, y in zip(row, pivot)]
            common = gcd(*updated)
            rows[i] = [x//common for x in updated] if common > 1 else updated

    obj = rows[-1]
    z = Fraction(obj[-1], obj[-2])
    y = {j: Fraction(rows[i][-1], rows[i][j]) for i, j in enumerate(basis) if j < m}
    assert sum(y.values()) == z and all(v >= 0 for v in y.values())
    assert all(sum(row[j]*v for j, v in y.items()) <= b for row, b in zip(matrix, rhs))
    dual = obj[m:m+n]
    assert obj[-2] > 0 and min(dual) >= 0
    assert sum(a*b for a, b in zip(dual, rhs)) == obj[-1]
    assert all(sum(a*v for a, v in zip(dual, col)) >= obj[-2] for col in zip(*matrix))
    return z


def optima(costs, best, bounds):
    """Enumerate all permutations, then solve the unrestricted lottery LP.

    Each nonnegative variable y is a permutation's mass divided by the
    target ratio. Its total z is the reciprocal ratio. Maximizing z under
    the two sets of completion bounds is equivalent to minimizing the ratio
    if z > 0. Optimum z = 0 certifies infeasibility.
    """
    n = len(costs)
    if not n:
        return Fraction(1), Fraction(1)
    columns = [completions(costs, o) for o in permutations(range(n))]
    fixed = min((max(Fraction(t, d) for t, d in zip(c, best)) for c in columns
                 if all(t <= limit for t, limit in zip(c, bounds))), default=None)
    matrix = [list(row) for row in zip(*columns)]
    for i, limit in enumerate(bounds):
        matrix.append([limit.denominator*t-limit.numerator for t in matrix[i]])
    z = _simplex(matrix, list(best) + [0]*n)
    return fixed, (1/z if z else None)
