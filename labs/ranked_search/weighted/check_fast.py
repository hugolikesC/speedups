"""Independent breakpoint and equality tests for the fast guarded solver."""

import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, permutations, product
from random import Random
from sys import hash_info

from fast import expected
from guarded import _data, _expected
from guard_test.oracle import oracle
from weighted import _assemble, _targets

counts = Counter()


def compare(costs, orders, cap, exhaustive=True):
    p, fav, f, d, alpha = _data(costs, orders, cap)
    ranked = sorted(range(len(p)), key=d.__getitem__)
    args = p, fav, f, ranked, d, alpha
    beta, witness, scans = expected(*args)
    old, _, jumps = _expected(*args)
    h = len(set(F(fi, di) for fi, di in zip(f, d)))
    assert beta == old and 1 <= scans <= 1 + (h-1).bit_length()
    counts["compared"] += 1
    if exhaustive:
        assert oracle(costs, orders, cap)[1] == beta
        counts["exhaustive"] += 1

    # An exact lower certificate. Tied jobs use the best side.
    assert witness and len(set(witness)) == len(witness)
    best = [i for i in witness if beta*d[i] <= alpha*f[i]]
    fixed = [i for i in witness if beta*d[i] > alpha*f[i]]
    assert best
    w = sum(p[i] for i in witness)
    g = (w*w + sum(p[i]**2 for i in witness)) // 2
    assert g == alpha * sum(p[i]*f[i] for i in fixed) + beta * sum(p[i]*d[i] for i in best)
    limits = tuple(min(alpha*fi, beta*di) for fi, di in zip(f, d))
    assert [limits[i] for i in witness] == sorted(limits)[:len(witness)]

    # An exact upper certificate from the actual lottery assembly.
    q = alpha.denominator * beta.denominator
    scaled = tuple(int(t*q) for t in limits)
    base, y = _targets(p, scaled, F(1, q))
    lot = _assemble(p, d, beta, witness, base, y)
    assert all(mu <= limit for mu, limit in zip(lot.expected, limits))
    if len(p) <= 64:
        total = 0
        means = [F(0)] * len(p)
        for prob, order in lot.support():
            assert prob > 0 and sorted(order) == list(range(len(p)))
            total += prob
            elapsed = 0
            for i in order:
                elapsed += p[i]
                means[i] += prob*elapsed
        assert total == 1 and tuple(means) == lot.expected
    return beta, scans, jumps


def exact_caps(p, orders):
    # For each possible switch r=f_i/d_i, find the smallest alpha for which
    # x=alpha*r is feasible. Enumerate every subset without using prefix order.
    _, _, f, d, _ = _data(p, orders, 1)
    for r in sorted(set(F(fi, di) for fi, di in zip(f, d))):
        cost = [w * min(fi, r*di) for w, fi, di in zip(p, f, d)]
        alpha = F(1)
        for size in range(1, len(p)+1):
            for group in combinations(range(len(p)), size):
                w = sum(p[i] for i in group)
                g = (w*w + sum(p[i]**2 for i in group)) // 2
                alpha = max(alpha, F(g, sum(cost[i] for i in group)))
        assert compare(p, orders, alpha)[0] == alpha*r
        counts["equalities"] += 1
        eps = F(1, 2**257)
        for near in (alpha-eps, alpha+eps):
            if near >= 1:
                compare(p, orders, near)


def rotations(n):
    ids = tuple(range(n))
    return tuple(ids[j:]+ids[:j] for j in ids)


def main(quick):
    assert expected((), (), (), (), (), 1) == (1, (), 0)
    rng = Random(6296)
    for n in range(1, 4 if quick else 5):
        for p in product((1, 2), repeat=n):
            for perm in permutations(range(n)):
                exact_caps(p, [tuple(range(n)), perm])
    for n in range(2, 6 if quick else 8):
        for _ in range(2 if quick else 6):
            p = [rng.randrange(1, 16) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(rng.randrange(1, n+2))]
            exact_caps(p, orders)
    for n in (2, 5, 7):
        exact_caps([1]*n, rotations(n))
        p = [(2**4096 + i**2) * (i+1) for i in range(n)]
        for cap in (1, F(29, 20), 1+F(1, 2**2048), 2**2048):
            compare(p, rotations(n), cap)
    for n in ([2, 3, 8, 32] if quick else [2, 3, 8, 32, 128, 256, 512]):
        costs = (1, 1, *(5*4**j for j in range(n-2)))
        beta, scans, slow = compare(costs, rotations(n), F(29, 20), n <= 7)
        assert beta == F(31, 20) and slow == n+1
        print(f"n={n}: {scans} fast scans, {slow} jump scans")
    # Several breakpoints with equal Fraction hashes.
    p = [1] + [i*hash_info.modulus for i in range(1, 32)]
    compare(p, rotations(len(p)), F(11, 10), False)
    print(dict(counts))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    main(parser.parse_args().quick)
