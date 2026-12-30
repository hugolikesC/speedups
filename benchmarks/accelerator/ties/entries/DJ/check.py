from itertools import permutations

from candidate import rank


def item(first, second):
    return {"a": first, "b": second, "payload": []}


def verify(rows):
    allowance = {}
    for row in rows:
        ident = id(row)
        allowance[ident] = allowance.get(ident, 0) + 1

    def watched(field, limit):
        left = allowance.copy()

        def key(row):
            assert limit != 0
            ident = id(row)
            left[ident] -= 1
            assert left[ident] >= 0
            return row[field]

        return key

    def check(actual, expected):
        assert type(actual) is tuple and len(actual) == len(expected)
        assert all(a is b for a, b in zip(actual, expected))

    ordered = tuple(sorted(rows, key=lambda row: (row["a"], row["b"])))
    by_first = tuple(sorted(rows, key=lambda row: row["a"]))
    for limit in (None, 10**100, *range(len(rows) + 2)):
        a, b = watched("a", limit), watched("b", limit)
        check(rank(rows, a, b, limit), ordered[:limit])
        same = watched("a", limit)
        check(rank(rows, same, same, limit), by_first[:limit])


def forbidden(row):
    raise AssertionError("Unexpected call")


verify(())
verify((item(0, b""),))
shared = item(-3, b"z")
equal = item(-3, b"z")
verify((shared, equal))
verify((shared, equal, shared, equal))
verify((shared, item(-3, b"a"), equal, item(-3, b"a"), shared))
verify((item(10**90, "x"), item(-10**90, "y"), item(0, "")))
verify((item(b"x", -2), item(b"\x00", 4), item(b"x", -3), item(b"\xff", 2)))
verify((item("雪", 5), item("雪", 1), item("", 2), item("", 2), item("雪", -7)))
for order in permutations((shared, item(-3, b"a"), item(4, b""), item(-9, b"z"))):
    verify(order[:2])
    verify(order)
    verify(order + (equal, shared))

distinct = (item(3, b""), item(1, b""), item(2, b""))
assert rank(distinct, forbidden, forbidden, 0) == ()
for limit in (None, 1, 2, 10**100):
    answer = rank(distinct, lambda row: row["a"], forbidden, limit)
    expected = (distinct[1], distinct[2], distinct[0])[:limit]
    assert tuple(map(id, answer)) == tuple(map(id, expected))
