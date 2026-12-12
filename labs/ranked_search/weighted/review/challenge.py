"""Finite adversarial checks for weighted singleton-or-hit schedules. Python 3.10+."""

import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, permutations, product
import json
from math import isqrt
from random import Random

from construct import decompose, ratio, targets
from oracle import completion, solve

counters = Counter()


def check(p, d, lp=False, sets=True, hits=False, scale=1):
    n = len(p)
    r = ratio(p, d)
    order, s = targets(p, d, r)
    lottery = decompose(p, order, s)
    assert sum(lottery.values()) == 1 and all(x > 0 for x in lottery.values())
    assert all(sorted(row) == list(range(n)) for row in lottery)
    outcomes = [(completion(p, row), mass) for row, mass in lottery.items()]
    means = [sum(finish[i] * mass for finish, mass in outcomes) for i in range(n)]
    assert all(mu == target + F(w, 2) for mu, target, w in zip(means, s, p))
    assert max(mu/x for mu, x in zip(means, d)) == r
    counters["instances"] += 1
    counters["below_one"] += r < 1
    counters["full_support"] += len(lottery) == n
    counters["reordered"] += any(d[i] > d[j] for i, j in zip(order, order[1:]))
    counters["initial_ties"] += len(set(s)) < n
    if lp:
        result = solve(p, d)
        assert result.ratio == r
        counters["simplex"] += 1
        counters["pivots"] += result.pivots
    if sets:
        best = F(0)
        for size in range(1, n+1):
            for subset in combinations(range(n), size):
                w = sum(p[i] for i in subset)
                q = sum(p[i]**2 for i in subset)
                trial = F(w*w+q, 2*sum(p[i]*d[i] for i in subset))
                best = max(best, trial)
                if trial == r:
                    assert all(r*d[i] <= w if i in subset else r*d[i] >= w+p[i]
                               for i in range(n))
                assert 2*sum(p[i]*s[i] for i in subset) >= w*w
                counters["subset_tests"] += 1
                if hits:
                    arrival = sum(min(row[i] for i in subset)*mass for row, mass in outcomes)
                    assert arrival <= r * min(d[i] for i in subset)
                    counters["hit_tests"] += 1
        assert best == r
    if scale != 1:
        pp = tuple(w*scale for w in p)
        dd = tuple(x*scale for x in d)
        assert ratio(pp, dd) == r and decompose(pp, *targets(pp, dd, r)) == lottery
        counters["scaled"] += 1
    return r


def solo(p, orders):
    deadlines = tuple(map(min, zip(*(completion(p, row) for row in orders))))
    n, k = len(p), min(len(p), len(orders))
    charges = [(F(sum(w for w, d in zip(p, deadlines) if d <= t), t), t)
               for t in set(deadlines)]
    c, t = max(charges)
    r = ratio(p, deadlines)
    assert 1 <= r <= c <= k and c / r <= F(2*k, k+1)
    due = [(w, d) for w, d in zip(p, deadlines) if d <= t]
    W = sum(w for w, _ in due)
    Q = sum(w*w for w, _ in due)
    D = sum(w*d for w, d in due)
    assert 2*D*k <= 2*W*t*k - W*W + k*Q
    q, rem = divmod(n, k)
    a, b = q+1, q+2
    x = b*(k-rem)*q + a*rem*(q+1)
    assert a*b*r*r - (x+a+b)*r + n+1 <= 0
    counters["family_bounds"] += 1
    return deadlines


def envelope(n, k):
    """Verify the extremal quadratic and a near-attaining integer construction."""
    k = min(k, n)
    q, rem = divmod(n, k)
    a, b = q+1, q+2
    x = b * (k-rem) * q + a * rem * (q+1)
    B = x+a+b
    D = B*B - 4*a*b*(n+1)
    assert D == (x+1)**2 - 4*a*rem*(q+1)
    if rem:
        assert (x-1)**2 < D < (x+1)**2 and D != x*x
    else:
        assert isqrt(D)**2 == D
    scale = 10**10
    r0 = F(B*scale + isqrt(D*scale*scale), 2*a*b*scale)
    p, groups = [], []
    for j in range(k):
        length = q + int(j < rem)
        cost = round(scale / ((length+1)*r0-1))
        groups.append(list(range(len(p), len(p)+length)))
        p.extend([cost]*length)
    orders = [part + [i for i in range(n) if i not in part] for part in groups]
    d = solo(p, orders)
    r = check(p, d, sets=n <= 8, hits=n <= 7)
    assert a*b*r*r - B*r + n+1 <= 0
    assert abs(r-r0) < F(1, 10**8) and (rem or r == r0)
    counters["envelopes"] += 1


def determinant(rows):
    if len(rows) == 1:
        return rows[0][0]
    return sum((-1)**i * row[0] * determinant([r[1:] for r in rows[:i]+rows[i+1:]])
               for i, row in enumerate(rows))


def sharp(p, d):
    """No n−1 centered completion vectors are linearly dependent for these examples."""
    n = len(p)
    r = ratio(p, d)
    assert 2*r*sum(x*y for x,y in zip(p,d)) == sum(p)**2 + sum(x*x for x in p)
    assert len(decompose(p, *targets(p, d, r))) == n
    vectors = [tuple(r.denominator*x-r.numerator*w for x, w in zip(completion(p, perm), d))
               for perm in permutations(range(n))]
    for group in combinations(vectors, n-1):
        assert determinant([v[:-1] for v in group]) != 0, (p, group)
        counters["support_minors"] += 1


def test(quick):
    rng = Random(60387)
    # Cover ties, broken ties after clipping, maximum prefixes and arbitrary
    # deadlines that no complete order could realize.
    for p, d in [((1,), (2,)), ((1,9), (9,10)), ((1,2,7,5), (1,2,10,8)),
                 ((1,)*5, (1,1,4,5,200)), ((1,2,3,4), (10,)*4),
                 ((2,5,7,3,8), (2,5,7,3,8))]:
        check(p, d, lp=True, hits=True, scale=10**90+7)
    options = list(product(range(1,4), range(3)))
    for n in range(1, 4 if quick else 6):
        for sample in combinations_with_replacement(options, n):
            p = tuple(w for w, _ in sample)
            d = tuple(w+offset for w, offset in sample)
            check(p, d, lp=True, hits=True)
    for n, k in [(3,3), (4,2)]:
        perms = list(permutations(range(n)))
        for p in product((1,2), repeat=n):
            for extras in product(perms, repeat=k-1):
                d = solo(p, (tuple(range(n)), *extras))
                assert 1 <= check(p, d, lp=True, hits=True) <= k
                counters["solo"] += 1
    for n in range(2, 7 if quick else 11):
        for j in range(8 if quick else 48):
            p = [rng.randrange(1, 31) for _ in range(n)]
            if j % 3 == 0:
                d = [rng.randrange(w, sum(p)*3) for w in p]
            elif j % 3 == 1:
                d = [max(p)]*n
            else:
                d = solo(p, [rng.sample(range(n), n) for _ in range(4)])
            check(p, d, hits=True, lp=n <= 6 or (n == 7 and j < 3), scale=10**(j%14)+1)
    for n in range(1, 7 if quick else 17):
        for k in range(1, n+3):
            envelope(n, k)
    for n in range(1, 17):
        for k in range(1, n+1):
            orders = [[j] + [i for i in range(n) if i != j] for j in range(k)]
            p = [1]*n
            d = solo(p, orders)
            assert d[:k] == (1,)*k and ratio(p, d) == F(k+1, 2)
            counters["benefit_attainments"] += 1
    for n in (2,3,4):
        p = (97,101,103,107)[:n]
        sharp(p, p)
    for p in ((1,1), (2,1,1), (1,2,2,3)):
        base = tuple(range(len(p)))
        split = len(p)//2
        orders = [base, base[split:]+base[:split]]
        d = tuple(map(min, zip(*(completion(p, row) for row in orders))))
        sharp(p, d)
    for bits in ((63, 257) if quick else (63, 257, 4097)):
        p = [rng.getrandbits(bits)+1 for _ in range(5)]
        d = [w+rng.getrandbits(bits//2) for w in p]
        check(p, d, lp=bits<1000, hits=True, scale=2**127)
        if bits > 1000:
            check(p[:3], d[:3], lp=True, hits=True)
    for n in ((16,) if quick else (32, 64, 127)):
        p = [rng.randrange(10**6, 10**7) for _ in range(n)]
        d = solo(p, [rng.sample(range(n), n) for _ in range(8)])
        check(p, d, sets=False, scale=10**30)
    print(json.dumps(dict(counters), sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run these checks without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    test(parser.parse_args().quick)
