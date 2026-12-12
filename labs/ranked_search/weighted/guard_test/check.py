#!/usr/bin/env python3
"""Independent primal checks and exact edge cases for the guarded-search oracle."""
from fractions import Fraction as F
from itertools import combinations, permutations, product
import json
from pathlib import Path
from random import Random

from oracle import oracle


def require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def finish(costs, order):
    return tuple(sum(costs[j] for j in order[:order.index(i)+1]) for i in range(len(costs)))


def linear(rows):
    """Tiny integer elimination followed by exact rational substitution."""
    n = len(rows)
    for j in range(n):
        pivot = next((i for i in range(j, n) if rows[i][j]), None)
        if pivot is None:
            return None
        rows[j], rows[pivot] = rows[pivot], rows[j]
        for i in range(j+1, n):
            v, w = rows[j][j], rows[i][j]
            if w:
                rows[i] = [v*a-w*b for a, b in zip(rows[i], rows[j])]
    x = [F(0)]*n
    for i in reversed(range(n)):
        rest = sum(rows[i][j]*x[j] for j in range(i+1, n))
        x[i] = (F(rows[i][-1])-rest)/rows[i][i]
    return x


def primal(costs, orders, alpha, *, limit=None, supplied_only=False):
    """For n<=3, minimize beta directly over probability-simplex vertices.

    This uses no subset bound. The weighted sum of completions is constant,
    hence Carathéodory permits n schedules. Active zero weights are covered
    by enumerating smaller supports.
    """
    n = len(costs)
    require(1 <= n <= 3, "primal size")
    f = finish(costs, orders[0])
    d = tuple(map(min, zip(*(finish(costs, seq) for seq in orders))))
    allowed = orders if supplied_only else permutations(range(n))
    candidates = [finish(costs, seq) for seq in allowed]
    best = None
    a, b = alpha.numerator, alpha.denominator
    for k in range(1, (limit or n)+1):
        for mix in combinations(candidates, k):
            coefficients = list(zip(*mix))
            # Variables are k probabilities and beta. Choose k tight caps
            # in addition to total mass one. Singular choices do not pin a vertex.
            equations = [[b*z for z in c]+[0, a*f[i]] for i, c in enumerate(coefficients)]
            equations += [list(c)+[-d[i], 0] for i, c in enumerate(coefficients)]
            for active in combinations(equations, k):
                x = linear([[1]*k+[0, 1]] + list(active))
                if x is None or min(x[:-1]) <= 0:
                    continue
                beta = x[-1]
                if best is not None and beta >= best:
                    continue
                means = [sum(w*y for w, y in zip(x[:-1], row)) for row in coefficients]
                if all(y <= alpha*f[i] and y <= beta*d[i] for i, y in enumerate(means)):
                    best = beta
    require(best is not None, "no feasible primal vertex")
    return best


def vectors():
    data = json.loads(Path(__file__).with_name("vectors.json").read_bytes())
    checked = 0
    for row in data:
        p, orders = row["costs"], row["orders"]
        alpha, det, exp = (F(row[k]) for k in ("alpha", "deterministic", "expected"))
        pair = oracle(iter(p), map(iter, orders), alpha)
        require(pair == (det, exp) and all(type(x) is F for x in pair), row["case"])
        remapped = [[len(p)-1-i for i in seq] for seq in orders]
        require(oracle(p[::-1], remapped, alpha) == pair, "ID symmetry")
        scale = 2**79+1
        require(oracle([scale*x for x in p], orders, alpha) == pair, "scale symmetry")
        if 1 <= len(p) <= 3:
            require(primal(p, orders, alpha) == exp, "fixture primal")
            checked += 1
    return len(data), checked


def two_blocks():
    count = 0
    for a, b in product(range(1, 10), repeat=2):
        forward, reverse = 1+F(a, b), 1+F(b, a)
        x0 = F(a*a, a*a+b*b)
        for alpha in (F(1), F(5, 4), F(3, 2), F(2), reverse, reverse-F(1, 1000),
                      reverse+F(1, 1000), 1+F(a*b, a*a+b*b)):
            prob = min(x0, (alpha-1)*F(a, b))
            exp = max(1+prob*F(b, a), 1+(1-prob)*F(a, b))
            det = min(forward, reverse) if alpha >= reverse else forward
            require(oracle([a, b], [[0, 1], [1, 0]], alpha) == (det, exp), "two-block formula")
            count += 1
    return count


def mixtures():
    abc, acb, bac, bca, cab = (0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1)
    tied = [abc, bca, cab]
    require(primal([1]*3, tied, F(3, 2), limit=2) == F(7, 3), "support-two bound")
    require(primal([1]*3, tied, F(3, 2)) == F(9, 4), "support-three bound")
    require(primal([2, 1, 1], [abc, bca], F(5, 4), supplied_only=True) == F(5, 2),
            "supplied orders alone")
    require(primal([2, 1, 1], [abc, bca], F(5, 4)) == 2, "new order allowed")
    for p, lottery, target in (
        ([1]*3, [abc, acb, acb, bca], (F(3, 2), F(9, 4), F(9, 4))),
        ([2, 1, 1], [abc, bac], (F(5, 2), F(2), F(4))),
    ):
        means = tuple(F(sum(col), len(lottery)) for col in zip(*(finish(p, seq) for seq in lottery)))
        require(means == target, "explicit witness")


def families():
    rng = Random(97241)
    checked = 0
    for n in range(2, 7):
        for _ in range(12):
            p = [rng.randrange(1, 18) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(rng.randrange(2, n+3))]
            f = finish(p, orders[0])
            d = tuple(map(min, zip(*(finish(p, seq) for seq in orders))))
            endpoint = max(F(a, b) for a, b in zip(f, d))
            require(oracle(p, orders, 1) == (endpoint, endpoint), "unit cap")
            grid = sorted({F(1), F(6, 5), F(5, 4), F(3, 2), F(2), F(3), F(sum(p))})
            pairs = [oracle(p, orders, a) for a in grid]
            det, exp = zip(*pairs)
            require(all(1 <= e <= c for c, e in pairs), "relaxation")
            for curve in (det, exp):
                require(list(curve) == sorted(curve, reverse=True), "nonmonotone")
            slopes = [(v-u)/(b-a) for u, v, a, b in zip(exp, exp[1:], grid, grid[1:]) if a != b]
            require(slopes == sorted(slopes), "nonconvex expected frontier")
            c, r = pairs[-1]
            require(oracle(p, orders, c)[0] == c and oracle(p, orders, r)[1] == r,
                    "dormant cap")
            if n == 3:
                a = rng.choice(grid)
                require(primal(p, orders, a) == oracle(p, orders, a)[1], "random primal")
                checked += 1
    return checked


def invalid():
    for p, orders, a in (([0], [[0]], 1), ([False], [[0]], 1), ([1], [], 1),
                         ([1], [[True]], 1), ([1, 2], [[0]], 1), ([1, 2], [[0, 0]], 1),
                         ([1], [[1]], 1), ([1], [[0]], F(3, 4)), ([1], [[0]], 1.5)):
        try:
            oracle(p, orders, a)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")


if __name__ == "__main__":
    invalid()
    count, primal_count = vectors()
    two = two_blocks()
    mixtures()
    primal_count += families()
    print(f"PASS {count} saved vectors, {two} two-block checks, {primal_count} full primal "
          "comparisons, two mixture counterexamples and 60 seeded families")
