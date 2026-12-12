"""Cross-check exact plans, supports, certificates and all small hit sets."""

from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import permutations, product
from math import lcm
from random import Random

from example import BILLING, ORDERS, PAGES, RECENT
from many import Infeasible, protect
from oracle import completions, optima, reference


def _subsets(p, d, limits):
    """Independent exponential enumeration of disjoint cap/comparison sets."""
    q = lcm(*(x.denominator for x in limits))
    count = 1 << len(p)
    weight, g, h, cost = [[0]*count for _ in range(4)]
    best = F()
    for s in range(1, count):
        k = s & -s
        i = k.bit_length()-1
        r = s-k
        weight[s] = weight[r]+p[i]
        g[s] = g[r]+q*p[i]*weight[s]
        h[s] = h[r]+p[i]*int(q*limits[i])
        cost[s] = cost[r]+q*p[i]*d[i]
        if g[s] > h[s]:
            return None
        t = s
        while t:
            v = g[s]-h[s-t]
            if v*best.denominator > cost[t]*best.numerator:
                best = F(v, cost[t])
            t = (t-1) & s
    return best


def _area(p, ids):
    return (sum(p[i] for i in ids)**2 + sum(p[i]**2 for i in ids))//2


def _failure(p, bounds, result, expected):
    ids = result.prefix
    assert ids and len(set(ids)) == len(ids)
    if expected:
        assert result.required == _area(p, ids)
        assert result.allowed == sum(p[i]*bounds[i] for i in ids)
    else:
        assert result.required == sum(p[i] for i in ids)
        assert result.allowed == max(bounds[i] for i in ids)
    assert result.required > result.allowed


def _verify(p, d, bounds, ratio, support):
    assert sum(x for x, _ in support) == 1
    assert len({o for _, o in support}) == len(support) <= max(len(p), 1)
    assert all(x > 0 and sorted(o) == list(range(len(p))) for x, o in support)
    cols = [(x, completions(p, o)) for x, o in support]
    mean = tuple(sum(x*c[i] for x, c in cols) for i in range(len(p)))
    assert all(t <= limit for t, limit in zip(mean, bounds))
    assert max((t/v for t, v in zip(mean, d)), default=F(1)) == ratio
    for mask in range(1, 1 << len(p)):
        hit = [i for i in range(len(p)) if mask >> i & 1]
        work = sum(x*min(c[i] for i in hit) for x, c in cols)
        assert work <= ratio*min(d[i] for i in hit)
        assert work <= min(bounds[i] for i in hit)
    return mean


def check(p, orders, caps=None, limits=None, *, lp=True):
    d, bounds = reference(p, orders, caps, limits)
    plan = protect(iter(p), map(iter, orders), None if caps is None else iter(caps),
                   limits=None if limits is None else iter(limits))
    assert plan.costs == tuple(p) and plan.best == d and plan.limits == bounds
    fixed, lot = plan.fixed, plan.lottery
    observed = (getattr(fixed, "ratio", None), getattr(lot, "ratio", None))
    case = p, orders, caps, limits
    if lp:
        exact = optima(p, d, bounds)
        assert observed == exact, (case, observed, exact)
    assert observed[1] == (_subsets(p, d, bounds) if p else F(1)), case
    if isinstance(fixed, Infeasible):
        _failure(p, bounds, fixed, False)
    else:
        _verify(p, d, bounds, fixed.ratio, [(F(1), fixed.order)])
        assert lot.ratio <= fixed.ratio
    if isinstance(lot, Infeasible):
        _failure(p, bounds, lot, True)
        assert plan.scans == 0
    else:
        assert lot.costs == tuple(p) and lot.deadlines == d
        assert _verify(p, d, bounds, lot.ratio, list(lot.support())) == lot.expected
        if p:
            size = len({x/y for x, y in zip(bounds, d)})
            assert 1 <= plan.scans <= 1+(size-1).bit_length()
            group = lot.witness
            assert len(set(group)) == len(group)
            assert any(lot.ratio*d[i] <= bounds[i] for i in group)
            assert _area(p, group) == sum(p[i]*min(bounds[i], lot.ratio*d[i]) for i in group)
        else:
            assert plan.scans == 0
    return observed


def boundary():
    assert check((), [()]) == (1, 1)
    assert check([1], [[0]], [None], [0]) == (None, None)
    assert check(PAGES, ORDERS, [RECENT, BILLING, None]) == (F(7, 3), F(56, 27))
    for scale in [1, 17, (1 << 4096)+7]:
        p, o = [scale]*2, [(0, 1), (1, 0)]
        delta = F(1, 2**127)
        for offset in [-delta, 0, delta]:
            cap = F(3, 2)+offset
            answer = (None, None if offset < 0 else F(3, 2))
            assert check(p, o, [cap]*2) == answer
            assert check(p, o, limits=[scale*cap]*2) == answer
            assert check(p, o, [2+offset]*2) == (None if offset < 0 else 2, F(3, 2))
    # Skipping the first locally unhelpful prefix misses the second one.
    orders = [(1, 2, 0), (2, 1, 0), (0, 1, 2)]
    assert check([1, 2, 2], orders, [2, 2, None]) == (5, F(17, 9))
    assert check([1, 2, 2], orders, [F(13, 8), F(13, 8), None]) == (None, 4)
    # Tight equality and several large, unrelated cap denominators.
    big = 2**191
    check([1]*5, list(permutations(range(5))), [3]*120)
    check([1, 2, 3, 4, 5], [(0, 1, 2, 3, 4), (3, 2, 1, 0, 4)],
          limits=[v+F(1, big+i) for i, v in enumerate((1, 3, 6, 10, 15), 1)])
    check([big, 1, big+1, 2, 3], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], [F(5, 3), None])
    check([1, 1, 1, 1], [(0, 1, 2, 3), (3, 2, 1, 0)], limits=[3, 2, 4, 2])
    for args in [
        ([1], [], None, None), ([1], [[]], None, None),
        ([1], [[0, 0]], None, None), ([1], [[1]], None, None),
        ([1], [[-1]], None, None), ([1], [[False]], None, None),
        ([True], [[0]], None, None), ([0], [[0]], None, None),
        ([1.0], [[0]], None, None), ([1], [[0]], [1.0], None),
        ([1], [[0]], [F(9, 10)], None), ([1], [[0]], [True], None),
        ([1], [[0]], [], None), ([1], [[0]], [None, None], None),
        ([1], [[0]], None, []), ([1], [[0]], None, [1, 1]),
        ([1], [[0]], None, [-1]), ([1], [[0]], None, [True]),
    ]:
        p, orders, caps, bounds = args
        try:
            protect(p, orders, caps, limits=bounds)
        except ValueError:
            continue
        raise AssertionError(args)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O to enable certificate checks")
    boundary()
    tested = extra = 0
    choices = [None, 1, RECENT, BILLING, 2]
    for n in [1, 2, 3]:
        ids = tuple(range(n))
        orders = [ids, ids[::-1], ids[1:]+ids[:1]]
        for p in product([1] if args.quick else [1, 2], repeat=n):
            for caps in product(choices, repeat=3):
                check(p, orders, caps)
                tested += 1
    rng = Random(917263)
    for n in range(2, 9):
        count = 8 if args.quick else (100 if n != 6 else 28)
        for trial in range(count):
            p = [rng.randrange(1, 16) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(rng.randrange(1, 2*n+1))]
            caps = [rng.choice(choices+[None, None, F(7, 3)]) for _ in orders]
            if trial % 3 == 0:
                caps = None
            bounds = None
            if trial % 4:
                ref = completions(p, rng.choice(orders))
                bounds = [rng.choice([None, t, t+F(1, i+2), t-F(1, 10)])
                          for i, t in enumerate(ref)]
            if n <= 6:
                check(p, orders, caps, bounds)
                tested += 1
            else:
                check(p, orders, caps, bounds, lp=False)
                extra += 1
    print("Boundaries and invalid inputs passed")
    print("Further permutation and exact LP checks", tested)
    print("Additional exponential subset checks", extra)


if __name__ == "__main__":
    main()
