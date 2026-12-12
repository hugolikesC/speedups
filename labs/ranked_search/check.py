"""Differential checks for sparse priority merging and both work bounds."""
from fractions import Fraction
from itertools import permutations, product
from random import Random

if __package__:
    from .rankmerge import Plan, online
    from .probes import below, changed
    from .lottery import Lottery, expected_bound
else:
    from rankmerge import Plan, online
    from probes import below, changed
    from lottery import Lottery, expected_bound


def oracle(n, orders):
    ranks = list(range(1, n + 1))
    for order in orders:
        solo = dict.fromkeys((*order, *range(n)))
        for rank, i in enumerate(solo, 1):
            ranks[i] = min(ranks[i], rank)
    ids = sorted(range(n), key=lambda i: (ranks[i], i))
    det = rand = Fraction(1)
    total = 0
    for pos, block in enumerate(ids, 1):
        total += ranks[block]
        det = max(det, Fraction(pos, ranks[block]))
        rand = max(rand, Fraction(pos * (pos + 1), 2 * total))
    return ranks, ids, det, rand


def fewest(ranks, ids, factor):
    # Dynamic program over all adjacent cuts of this fixed permutation.
    n = len(ids)
    dp = [0] + [n] * n
    for i, block in enumerate(ids):
        for j in range(i, n):
            if ids[j] != block + j - i or j + 1 > factor * ranks[block]:
                break
            dp[j + 1] = min(dp[j + 1], dp[i] + 1)
    return dp[-1]


def completions(n, spans):
    result = [0] * n
    done = 0
    for lo, hi in spans:
        assert 0 <= lo < hi <= n
        done += hi - lo
        for i in range(lo, hi):
            assert result[i] == 0
            result[i] = done
    assert done == n
    return result


def expected(lottery, n):
    # Propagate means exactly through the precomputed transpositions.
    m = len(lottery._base)
    slots = list(map(Fraction, range(1, m + 1)))
    for a, b, take, total in reversed(lottery._swaps):
        assert 0 < take < total
        change = (slots[b] - slots[a]) * Fraction(take, total)
        slots[a] += change
        slots[b] -= change
    ans = [0] * n
    for i, pos in zip(lottery._base, slots):
        ans[i] = pos
    for lo, hi in lottery.tail():
        m += hi - lo
        for i in range(lo, hi):
            ans[i] = m
    return ans


def enumerate_draws(lottery, n):
    # Enumerate swap outcomes by exercising the actual public generator.
    means = [Fraction(0)] * n
    for bits in product((False, True), repeat=len(lottery._swaps)):
        weight = Fraction(1)
        it = iter(bits)

        class Choice:
            def randrange(self, total):
                return 0 if next(it) else total - 1

        for bit, (_, _, take, total) in zip(bits, lottery._swaps):
            weight *= Fraction(take if bit else total - take, total)
        ends = completions(n, lottery.ranges(Choice()))
        for i, end in enumerate(ends):
            means[i] += weight * end
    return means


def verify(n, orders, rng):
    ranks, ids, det, rand = oracle(n, orders)
    plan = Plan(n, *(iter(row) for row in orders))
    assert plan.k == len(orders) + 1 and plan.optimum == det
    assert list(plan.blocks()) == ids
    raw = [range(n)] + [dict.fromkeys((*row, *range(n))) for row in orders]
    wanted = list(dict.fromkeys(i for row in zip(*raw) for i in row))
    stream = []
    assert online(n, lambda a, b: stream.append((a, b)), *orders) is False
    assert [i for a, b in stream for i in range(a, b)] == wanted
    assert all(e <= det * d for e, d in zip(completions(n, stream), ranks))
    p = sum(d < i + 1 for i, d in enumerate(ranks))
    for factor in (det, max(det, 2), det + Fraction(1, 3)):
        ready = plan.prepare(factor)
        spans = ready.ranges
        ends = completions(n, spans)
        assert [i for a, b in spans for i in range(a, b)] == ids
        assert all(end <= factor * d for end, d in zip(ends, ranks))
        if factor >= 2:
            assert len(spans) <= 3 * p + (n - p + 2).bit_length() - 1
        if n <= 7:
            assert len(spans) == fewest(ranks, ids, factor)
    lot = Lottery(plan)
    expected_end = expected(lot, n)
    m = max((j for j, i in enumerate(ids, 1) if j > rand * ranks[i]), default=0)
    assert expected_bound(plan) == (rand, m) and lot.factor == rand
    assert all(t <= rand * d for t, d in zip(expected_end, ranks))
    assert max((t / Fraction(d) for t, d in zip(expected_end, ranks)), default=1) == rand
    completions(n, lot.ranges(rng))
    if n <= 5:
        assert enumerate_draws(lot, n) == expected_end
        brute = min(max((Fraction(j, ranks[i]) for j, i in enumerate(row, 1)),
                        default=1) for row in permutations(range(n)))
        assert brute == det
        for mask in range(1 << n):
            def probe(lo, hi):
                return any(mask & (1 << i) for i in range(lo, hi))
            assert plan.search(probe) is bool(mask)
            assert online(n, probe, *orders) is bool(mask)
            assert ready(probe) is bool(mask)
            assert lot.search(probe, rng) is bool(mask)


def boundaries():
    plan = Plan(20, [6, 6, 8, 0, 9], [6, 9, 5])
    def fail(*args):
        raise StopIteration("callback")
    for op in (plan.search, plan.prepare(), lambda f: online(20, f, [13]),
               lambda f: Lottery(plan).search(f, Random(8))):
        try:
            op(fail)
        except StopIteration as e:
            assert str(e) == "callback"
        else:
            raise AssertionError("swallowed callback failure")
    for args in ((-1,), (False,), (4.0,), (0, [0]), (2, [False]), (1, [1]),
                 (3, [0, 1, -1]), (2, [1.0])):
        try:
            Plan(*args)
        except ValueError:
            continue
        raise AssertionError("accepted invalid plan")
    for bad in (0, False, 3.5, "4", plan.optimum - Fraction(1, 1000)):
        try:
            plan.prepare(bad)
        except ValueError:
            continue
        raise AssertionError("accepted invalid factor")

    def late_failure():
        yield 5
        raise AssertionError("consumed beyond a hit")

    assert online(10, lambda lo, hi: lo == 5, late_failure())

    # The range-count bound is attained by isolated promotions.
    for power in range(3, 10):
        for p in range(1, min(10, 2**(power - 1) - 1)):
            gap = 2**power - 1
            n = 3*p + gap
            trial = Plan(n, range(p + gap, n, 2))
            assert trial.optimum == 2
            assert len(trial.prepare().ranges) == 3*p + power
    n = 10**35 + 19
    sparse = Plan(n, [n - 1], [n // 2])
    assert expected_bound(sparse) == (2, 3)
    for spans in (sparse.ranges(), Lottery(sparse).ranges(Random(31)), Plan(n).ranges(2)):
        frontier = 0
        for lo, hi in sorted(spans):
            assert lo == frontier < hi
            frontier = hi
        assert frontier == n
    # Late physical IDs can be cheap to plan. An exact factor of one
    # forces singleton batches, which must stay lazy on this huge domain.
    assert expected_bound(Plan(n, [n - 1])) == (Fraction(3, 2), 2)
    assert next(Lottery(Plan(n)).ranges(Random(1))) == (0, 1)


def adapters():
    for size in (0, 1, 7, 23, 45):
        for width in (1, 2, 7, 22):
            n = (size + width - 1) // width
            plan = Plan(n, reversed(range(n)), range(0, n, 3)).prepare()
            original = bytes(range(size))
            for pos in range(-1, size):
                copy = bytearray(original)
                values = list(range(1, size + 1))
                if pos >= 0:
                    copy[pos] ^= 1
                    values[pos] *= -1
                assert plan(changed(n, width, original, bytes(copy))) is (pos >= 0)
                assert plan(below(n, width, values)) is (pos >= 0)
    for fn, args in ((changed, (1, 1, b"a", b"ab")), (changed, (2, 1, b"x", b"y")),
                     (below, (0, 0, [])), (below, (1, 1, [1, 2]))):
        try:
            fn(*args)
        except ValueError:
            continue
        raise AssertionError("accepted inconsistent layout")


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    rng = Random(2748)
    count = 0
    # Every feasible earliest-rank vector can be realized by these shortlists.
    for n in range(8):
        for ranks in product(*(range(1, i + 2) for i in range(n))):
            orders = [(*range(d - 1), i) for i, d in enumerate(ranks) if d <= i]
            verify(n, orders, rng)
            count += 1
    for _ in range(200):
        n = rng.randrange(6, 80)
        orders = [[rng.randrange(n) for _ in range(rng.randrange(2 * n))]
                  for _ in range(rng.randrange(9))]
        verify(n, orders, rng)
    boundaries()
    adapters()
    print(f"Passed {count} exhaustive rank vectors, 200 generated plans, "
          "exact draw, coverage, probe, exception and huge-domain checks.")


if __name__ == "__main__":
    main()
