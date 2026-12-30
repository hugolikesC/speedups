from collections import Counter
from itertools import product

from candidate import rank


def check(rows, limit=None, same=False):
    saved = tuple(row.copy() for row in rows)
    allowed = Counter(map(id, rows))
    calls = [Counter(), Counter()]

    def reader(field):
        def key(row):
            token = id(row)
            calls[field][token] += 1
            assert calls[field][token] <= allowed[token]
            return row[field]
        return key

    expected = sorted(rows, key=lambda row: (row[0], row[0 if same else 1]))[:limit]
    primary = reader(0)
    actual = rank(rows, primary, primary if same else reader(1), limit)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(a is b for a, b in zip(actual, expected))
    assert rows == saved
    if limit == 0:
        assert not any(calls)
    return sum(calls[1].values())


def records(*pairs):
    return tuple({0: p, 1: s} for p, s in pairs)


def main():
    huge = 10**100
    a = {0: 2, 1: b"x"}
    equal = a.copy()
    pool = (a, equal, {0: 2, 1: b"a"}, {0: -huge, 1: b"\xff"})
    for rows in product(pool, repeat=4):
        for limit in range(5):
            check(rows, limit)

    increasing = records((-huge, "z"), (0, "a"), (huge, ""), (huge + 1, "y"))
    assert check(increasing) == check(increasing, 2) == 0
    boundary = records((b"a", "x"), (b"b", "z"), (b"d", "k"),
                       (b"b", "🌙"), (b"c", ""), (b"b", "a"))
    assert check(boundary, 2) == 3
    late = records(("", 2), ("a", 1), ("a", -9), ("Ω", 4), ("\x00", huge))
    groups = records(("a", 2), ("a", 1), ("b", 8), ("c", 9), ("c", -7))
    for rows in ((), (a,), (a, equal, a, equal), increasing, boundary, late, groups):
        for limit in (None, 0, 1, 2, 3, 4, huge):
            check(rows, limit)
            check(rows, limit, same=True)


if __name__ == "__main__":
    main()
