"""Independent enumeration of request equalities, cuts and legal joins."""
import argparse
from fractions import Fraction
from itertools import chain
from random import Random

from boundaries import Harm, Plan, plan, sharp_limits


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def replay(batches, k):
    """Explicit scratch and LRU lists. No eviction intervals or planner."""
    lru = []
    calls = 0
    for batch in batches:
        available = lru.copy()
        for key in batch:
            if key not in available:
                calls += 1
                available.append(key)
            if key in lru:
                lru.remove(key)
            lru.append(key)
            if len(lru) > k:
                lru.pop(0)
    return calls


def partitions(n):
    if not n:
        yield ()
        return
    for mask in range(1 << (n - 1)):
        yield tuple(i + 1 for i in range(n - 1) if mask & (1 << i)) + (n,)


def groups(batches, ends):
    start = 0
    for stop in ends:
        yield list(chain.from_iterable(batches[start:stop]))
        start = stop


def words(n, prefix=(), kinds=0):
    # Introduce new labels only in order of first occurrence. This lists
    # every equality pattern once, up to renaming IDs.
    if len(prefix) == n:
        yield prefix
        return
    for symbol in range(kinds + 1):
        yield from words(n, prefix + (str(symbol),), max(kinds, symbol + 1))


def compare(batches, k, limits, maxima):
    b = len(batches)
    costs = {}
    widths = {}
    for ends in partitions(b):
        merged = list(groups(batches, ends))
        costs[ends] = replay(merged, k)
        widths[ends] = max(map(len, merged), default=0)
    original = tuple(range(1, b + 1))
    split = costs[original]
    distinct = costs[(b,) if b else ()]
    saved = tuple(split - costs[original[:i] + original[i+1:]] for i in range(b - 1))
    isolated = tuple(costs[(i, b)] - distinct for i in range(1, b))
    n = sum(map(len, batches))
    for limit in limits:
        # Rightmost internal cuts break ties first, then earlier ones.
        best = min((cost, len(ends), ends[::-1]) for ends, cost in costs.items()
                   if widths[ends] <= limit)
        expected = Plan(best[2][::-1], best[0], split, distinct, saved, isolated)
        answer = plan(iter(batches), k, limit)
        require(answer == expected, (batches, k, limit, answer, expected))
        if n:
            key = n, k, limit
            gap, ratio = maxima.get(key, (0, Fraction(1)))
            maxima[key] = max(gap, split - best[0]), max(ratio, Fraction(split, best[0]))
    return len(limits)


def exhaustive(stop):
    checked = patterns = 0
    maxima = {}
    for n in range(1, stop + 1):
        for word in words(n):
            patterns += 1
            singletons = [[key] for key in word]
            for cuts in partitions(n):
                batches = list(groups(singletons, cuts))
                limits = range(max(map(len, batches)), n + 1)
                for k in range(1, n + 1):
                    checked += compare(batches, k, limits, maxima)
    for key, observed in maxima.items():
        require(sharp_limits(*key) == observed, (key, sharp_limits(*key), observed))
    return patterns, checked, len(maxima)


def edges():
    require(plan([], 1, 1) == Plan((), 0, 0, 0, (), ()), "empty stream")
    require(sharp_limits(0, 1, 1) == Harm(0, None), "zero denominator")
    require(plan([[]] * 77, 1, 1).ends == (77,), "empty batches")
    require(plan([[q] for q in "abca"], 1, 3) ==
            Plan((1, 4), 3, 4, 3, (0, 0, 0), (0, 1, 1)), "interacting cuts")
    require(plan([[q] for q in "aba"], 1, 2).merge_savings == (0, 1),
            "disjoint neighbors can share an incoming result")

    class Derived(str):
        pass

    for args in [([], True, 1), ([], 0, 1), ([], 1, False), ([], 1, -1),
                 ([["a", "b"]], 1, 1), ([("x",)], 1, 1), ([[None]], 1, 1),
                 ([[Derived("x")]], 1, 1)]:
        try:
            plan(*args)
        except (ValueError, TypeError):
            continue
        raise AssertionError(("invalid input accepted", args))

    rng = Random(91007)
    ids = ["", "a", "x\x00y", "\u00c5", "A\u030a", "widget-17", "009", "\U0001f33f"]
    for _ in range(48):
        batches = [[(" " + rng.choice(ids))[1:] for _ in range(rng.randrange(7))]
                   for _ in range(rng.randrange(1, 9))]
        initial = [row[:] for row in batches]
        k = rng.choice((1, 2, 5, 16, 64))
        limit = max(1, max(map(len, batches)))
        compare(batches, k, [limit, limit + 1, limit + 7], {})
        require(initial == batches, "modified input")

        def reused():
            row = []
            for values in batches:
                row[:] = values
                yield row
            row.clear()

        require(plan(reused(), k, limit) == plan(batches, k, limit), "borrowed list reused")


def witnesses():
    for n, k, limit in [(4112, 16, 64), (4160, 64, 64), (171, 64, 7), (12, 4, 3),
                        (9, 2, 3), (65, 16, 65), (45, 8, 1), (17, 1, 2), (32, 64, 5)]:
        cycle = [[str(i % (k + 1))] for i in range(n)]
        bound = sharp_limits(n, k, limit)
        answer = plan(cycle, k, limit)
        require(replay(groups(cycle, answer.ends), k) == answer.calls, (n, k, limit))
        require(answer.split_calls == n and n - answer.calls == bound.extra_calls, bound)
        # A partial last block can make a shorter cycle plus hot hits worse
        # by ratio. Both witnesses have the original request count.
        end = n if n <= k else n - (n - k) % limit
        padded = cycle[:end] + [cycle[end - 1]] * (n - end)
        second = plan(padded, k, limit)
        ratio = max(Fraction(n, answer.calls), Fraction(second.split_calls, second.calls))
        require(ratio == bound.ratio, (n, k, limit, ratio, bound))


def long_windows():
    # A separate quadratic dynamic program tries each legal start. It
    # snapshots actual boundary caches and never constructs intervals.
    rng = Random(52917)
    count = 0
    for b in (17, 31, 32, 33, 65, 129, 257):
        rows = [[str(rng.randrange(300)) for _ in range(rng.randrange(16))] for _ in range(b)]
        for k in (1, 16, 64):
            recent, caches = [], [set()]
            for row in rows:
                for key in row:
                    if key in recent:
                        recent.remove(key)
                    recent.append(key)
                    recent = recent[-k:]
                caches.append(set(recent))
            for limit in (17, 60, 512):
                best = [(0, 0, ())]
                for j in range(1, b + 1):
                    options, keys, length = [], set(), 0
                    for i in reversed(range(j)):
                        length += len(rows[i])
                        if length > limit:
                            break
                        keys.update(rows[i])
                        calls, blocks, previous = best[i]
                        options.append((calls + len(keys - caches[i]), blocks + 1, (j,) + previous))
                    best.append(min(options))
                answer = plan(rows, k, limit)
                require(best[-1] == (answer.calls, len(answer.ends), answer.ends[::-1]),
                        (b, k, limit))
                require(replay(groups(rows, answer.ends), k) == answer.calls, (b, k, limit))
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="also exhaust length six and check long windows")
    args = parser.parse_args()
    edges()
    witnesses()
    patterns, checks, extrema = exhaustive(6 if args.extended else 5)
    print(f"Passed {patterns} equality patterns, {checks} exhaustive planner comparisons "
          f"and {extrema} pairs of sharp bounds.")
    print("Also passed empty lists, a reused buffer, mixed Unicode IDs and cyclic witnesses.")
    if args.extended:
        print(f"Passed {long_windows()} independent checks on longer inputs.")


if __name__ == "__main__":
    main()
