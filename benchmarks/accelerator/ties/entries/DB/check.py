from collections import Counter

from candidate import rank


def same_rows(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(left is right for left, right in zip(actual, expected))


def check(rows, primary, secondary):
    ordered = sorted(rows, key=lambda row: (primary(row), secondary(row)))
    copies = Counter(map(id, rows))
    for limit in (None, 0, 1, 2, 3, 4, len(rows) // 2, len(rows), 10**100):
        def counted(key):
            remaining = copies.copy()

            def call(row):
                assert limit != 0 and remaining[id(row)] > 0
                remaining[id(row)] -= 1
                return key(row)

            return call

        result = rank(rows, counted(primary), counted(secondary), limit)
        same_rows(result, ordered[:limit])


def first(row):
    return row[0]


def second(row):
    return row[1]


class Opaque:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("Rows must never be compared")

    __lt__ = __eq__


check((), first, second)
check(([1, "only"],), first, second)
check((None, {}, [], Opaque(), Opaque(), None), lambda row: 0, lambda row: b"")
check(([4, "d"], [-2, "c"], [-1, "b"], [0, "a"]), first, second)

shared = [1, "m", {}]
equal = [1, "m", {}]
rows = (shared, [2, "d"], equal, shared, [0, "z"], [1, "a"], [2, "c"])
check(rows, first, second)
visited = []


def record(row):
    visited.append(first(row))
    return second(row)


same_rows(rank(rows, first, record, 2), (rows[4], rows[5]))
assert visited == [1] * 4
same_rows(rank(rows, first, second), (rows[4], rows[5], shared, equal, shared, rows[6], rows[1]))

families = (
    (-10**140, -2, -1, 0, 10**140),
    ("", "a", "a\x00", "é", "🌙"),
    (b"", b"a", b"a\x00", b"\x80", b"\xff"),
)
for p in families:
    for s in families:
        sample = tuple([p[3 * i % 5], s[(i // 5 + i) % 5], {}] for i in range(23))
        check(sample + (sample[2],), first, second)

seen = set()


def once(row):
    assert id(row) not in seen
    seen.add(id(row))
    return first(row)


same_rows(rank(sample, once, once), sorted(sample, key=first))
