"""Check greedy packing against every legal coarsening and Q's offline DP."""

import argparse
from fractions import Fraction
from itertools import chain
from pathlib import Path
from sys import path

from greedy import pack


def suffix(order, k):
    """Last k distinct IDs by last occurrence, oldest first."""
    return tuple(dict.fromkeys(reversed(order)))[:k][::-1]


def work(groups, k, warm=(), weights=None):
    """Literal scratch replay. Retain precisely the prescribed boundary."""
    cache = warm
    total = 0
    for group in groups:
        available = set(cache)
        for key in group:
            if key not in available:
                total += 1 if weights is None else weights[key]
                available.add(key)
        cache = suffix((*cache, *group), k)
    return total, cache


def coarsen(rows, stops):
    start = 0
    for stop in stops:
        yield list(chain.from_iterable(rows[start:stop]))
        start = stop


def partitions(n):
    if not n:
        yield ()
        return
    for mask in range(1 << (n - 1)):
        yield tuple(i + 1 for i in range(n - 1) if mask >> i & 1) + (n,)


def brute(rows, k, limit, warm=(), weights=None):
    """All subsets of internal cuts with no future-use or interval analysis."""
    choices = []
    for ends in partitions(len(rows)):
        groups = list(coarsen(rows, ends))
        if all(len(g) <= limit for g in groups):
            calls, _ = work(groups, k, warm, weights)
            choices.append((calls, len(ends), ends[::-1]))
    return min(choices)


def compare(plan, rows, k, limit, warm=()):
    before = [row.copy() for row in rows]
    packed = list(pack(iter(rows), limit))
    stops = tuple(end for end, _ in packed)
    groups = [g for _, g in packed]
    assert rows == before
    assert groups == list(coarsen(rows, stops))
    assert stops[-1:] == ((len(rows),) if rows else ())
    assert all(len(g) <= limit for g in groups)
    assert all(len(g) + len(rows[end]) > limit for end, g in packed[:-1])

    h, final = work(groups, k, warm)
    g, count, backwards = brute(rows, k, limit, warm)
    assert work(coarsen(rows, backwards[::-1]), k, warm) == (g, final)
    f = len(final) - len(warm)
    assert g <= h <= 2 * g - f, (rows, k, limit, warm, h, g, f)

    # Q starts cold. Fill the desired warm state in whole full-length rows.
    # No following nonempty row can join the last full row.
    prefix = []
    if warm:
        fill = [warm[0]] * (-len(warm) % limit) + list(warm)
        prefix = [fill[i:i+limit] for i in range(0, len(fill), limit)]
    trial = plan(iter(prefix + rows), k, limit)
    assert trial.calls == g + len(warm), (rows, k, limit, warm, trial)
    if not warm:
        assert (len(trial.ends), trial.ends[::-1]) == (count, backwards)
    return int(h > g), int(h == 2 * g - f and h > g)


def equality_patterns(n, kinds, prefix=()):
    if len(prefix) == n:
        yield prefix
    else:
        for i in range(kinds + 1):
            yield from equality_patterns(n, max(kinds, i + 1), prefix + (str(i),))


def exhaustive(plan):
    checks = warm_cases = losses = tight = 0
    for w in range(6):
        warm = tuple(map(str, range(w)))
        for n in range(6 - w):
            for ids in equality_patterns(n, w):
                for cuts in partitions(n):
                    rows = list(coarsen([[x] for x in ids], cuts))
                    for k in range(max(w, 1), 6):
                        for limit in range(max(map(len, rows), default=1), n + 2):
                            worse, equality = compare(plan, rows, k, limit, warm)
                            checks += 1
                            warm_cases += bool(warm)
                            losses += worse
                            tight += equality
    return checks, warm_cases, losses, tight


def edges(plan):
    for rows in ([], [[], [], []], [[], ["b"], [], ["a"], [], ["c"], []],
                 [["a", "b"], [], ["a", "b"], [], ["a"]]):
        for k, warm in ((1, ()), (1, ("a",)), (3, ("a", "b", "c")), (99, ())):
            for limit in (1, 2, 3, 8):
                if all(len(row) <= limit for row in rows):
                    compare(plan, rows, k, limit, warm)
    for bad, cap in (([], 0), ([], True), ([], 1.5), ([(1,)], 1),
                     ([[None]], 1), ([["a", "b"]], 1)):
        try:
            list(pack(bad, cap))
        except (TypeError, ValueError):
            continue
        raise AssertionError((bad, cap))

    # Exactly the first nonfitting row was consumed at each internal stop.
    seen = []
    row = []

    def source():
        for x in "abcdefgh":
            seen.append(x)
            row[:] = [x]
            yield row
        row.clear()

    result = pack(source(), 3)
    assert next(result) == (3, list("abc")) and len(seen) == 4
    row.clear()  # Already buffered by value.
    assert next(result) == (6, list("def")) and len(seen) == 7
    assert list(result) == [(8, list("gh"))]


def tight_family(plan):
    m = 17
    for k in (1, 2, 3, 16):
        for limit in (2, 3, 7, 64):
            state = tuple(f"a{i}" for i in range(k))
            keys = list(state) + [state[-1]] * ((1 - k) % limit)
            for j in range(m):
                fresh = f"b{j}"
                keys.extend([fresh] * (limit - 1) + [state[0]])
                state = suffix((*state, fresh, state[0]), k)
            rows = [[x] for x in keys]
            h, _ = work((g for _, g in pack(rows, limit)), k)
            g = plan(rows, k, limit).calls
            assert (h, g) == (k + 2 * m, k + m)

    rows = [[x] for x in "abaca"]
    prices = {"a": 1000, "b": 1, "c": 1}
    for warm, expected in (((), (3002, 1002)), (("a",), (2002, 2))):
        h, _ = work((g for _, g in pack(rows, 2)), 1, warm, prices)
        g = brute(rows, 1, 2, warm, prices)[0]
        assert (h, g) == expected


def sharp_rows(singletons):
    old = [f"a{i}" for i in range(16)]
    rows = [old * (2 if singletons else 1)]
    for i in range(64):
        n = 16 if singletons and i == 63 else 32
        new = [f"x{i}.{j}" for j in range(n)]
        left = new if n == 32 else new * 2
        right = old + new[:-16]
        rows.extend((left, right))
        old = new[:16]
    if singletons:
        return [[x] for x in chain.from_iterable(rows)]
    return rows


def sharp(plan):
    cases = [
        ("cycle", [[str(i % 17)] for i in range(4112)], 81, 80, Fraction(81, 80)),
        ("whole rows", sharp_rows(False), 4112, 2064, Fraction(257, 129)),
        ("singletons", sharp_rows(True), 4080, 2048, Fraction(255, 128)),
    ]
    for name, rows, expected_h, expected_g, ratio in cases:
        assert sum(map(len, rows)) == 4112
        h, end = work((g for _, g in pack(rows, 64)), 16)
        answer = plan(rows, 16, 64)
        g = answer.calls
        assert work(coarsen(rows, answer.ends), 16) == (g, end)
        assert (h, g, Fraction(h, g)) == (expected_h, expected_g, ratio)
        print(f"{name}: H={h}, G={g}, difference={h-g}, ratio={ratio}")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so checks are active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--q", type=Path,
                        default=Path(__file__).resolve().parents[1] / "Q",
                        help="directory containing Q's boundaries.py")
    args = parser.parse_args()
    path.insert(0, str(args.q))
    from boundaries import plan

    edges(plan)
    checks, warm, losses, tight = exhaustive(plan)
    print(f"{checks} exhaustive comparisons ({warm} warm), "
          f"{losses} greedy losses, {tight} nontrivial equalities.")
    tight_family(plan)
    sharp(plan)


if __name__ == "__main__":
    main()
