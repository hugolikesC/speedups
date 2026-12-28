"""Short exhaustive traces against an independent first-position oracle."""

from functools import lru_cache
from itertools import product
from operator import contains, eq, ge

from experiment import AtLeast, ByKey, ByTerm, Prefix, direct, examples, measure


def require(ok):
    if not ok:
        raise AssertionError("answer or operation count differed")


def traces(keys, options, match, index_type):
    n = len(keys)
    wanted = {q: next((i for i, key in enumerate(keys) if match(key, q)), None)
              for q in options}

    class Trace(index_type):
        def add(self, key, pos):
            additions.append(pos)
            super().add(key, pos)

    count = 0
    for queries in product(options, repeat=4):
        for first in (False, True):
            visits, additions = [], []

            def project(i):
                visits.append(i)
                return keys[i]

            find = Prefix(range(n), project, match, Trace, first=first)
            depths = [0, 0]
            for q in queries:
                got = find(q)
                require(type(got) is type(wanted[q]) and got == wanted[q])
                depths.append(n if got is None else got + 1)
                high, second = sorted(depths, reverse=True)[:2]
                built = high if first else second
                require(find.built == built and additions == list(range(built)))
                require(find.seen == (n if first else high))
                require(len(visits) == (high if first else high + second))
                for i in range(n):
                    touches = sum(i < d for d in depths)
                    require(visits.count(i) == min(touches, 1 if first else 2))
            count += 1
    return count


def repeated():
    _, rows, view, test, index, _ = next(examples())
    requests = ("absent",) * 4
    result, w = measure(rows, view, test, index, requests, "second")
    calls = 0

    def read(row):
        nonlocal calls
        calls += 1
        return view(row)

    for find in (direct(rows, read, test), Prefix(rows, read, test, index)):
        calls = 0
        memo = lru_cache(maxsize=1)(find)
        require(list(map(memo, requests)) == result == [None] * 4)
        require(calls == 512 and memo.cache_info().hits == 3)
    require(w.visits == 1024 and w.updates == 512 and w.gets == 2)


def vetoes():
    # Two rows indexed, then a late wide row. Decline on a hit and on a miss.
    rows = (("a",), ("b",), tuple("cdefg"), ("x",))
    for q, wanted in (("c", 2), ("x", 3), ("other", None)):
        result, w = measure(rows, lambda r: r, contains, ByTerm,
                            ("miss", "b", q, "a"), "second", lambda x: len(x) < 5)
        require(result == [None, 1, wanted, 0])
        require((w.guards, w.added, w.peak, w.held) == (3, 2, 2, 0))
        require(w.visits == 4 + 2 + (1 if q == "c" else 2) + 1)


def horizons():
    count = 0
    for _, rows, view, test, index, requests in examples():
        depths = [0, 0]
        expected = []
        for end, q in enumerate(requests, 1):
            wanted = next((i for i, row in enumerate(rows) if test(view(row), q)), None)
            expected.append(wanted)
            depths.append(len(rows) if wanted is None else wanted + 1)
            h, s = sorted(depths, reverse=True)[:2]
            for method, visits, added in (("direct", sum(depths), 0),
                                          ("eager", len(rows), len(rows)),
                                          ("first", h, h), ("second", h + s, s)):
                got, w = measure(rows, view, test, index, requests[:end], method)
                require(got == expected and (w.visits, w.added) == (visits, added))
                require(w.setup == (len(rows) if method == "eager" else 0))
                require(w.tests == (0 if method == "eager" else visits))
                if method == "second" and end == 1:
                    require(w.builds == w.updates == w.gets == 0)
                count += 1
    return count


if __name__ == "__main__":
    total = traces((), (None,), eq, ByKey)
    total += traces((0,), (0, 1), eq, ByKey)
    total += traces((None, 2, 0, 2, -1), (None, 2, 0, -1, 1), eq, ByKey)
    total += traces((-2, -2, 3, 0, 7), (-4, -2, 0, 7, 9), ge, AtLeast)
    total += traces(((), ("a", "a"), ("b",), ("c", "a"), ("c", "d")),
                    tuple("abcde"), contains, ByTerm)
    vetoes()
    repeated()
    print(total, "four-query traces,", horizons(), "application horizons, repeat cache and three late vetoes passed.")
