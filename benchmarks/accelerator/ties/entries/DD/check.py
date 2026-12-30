from collections import Counter
from operator import itemgetter

from candidate import rank


def check(rows, primary, secondary):
    ordered = sorted(rows, key=lambda row: (primary(row), secondary(row)))
    allowed = Counter(map(id, rows))
    for limit in (None, 0, 1, 2, 3, 6, 10, 17, len(rows), 10**100):
        def counted(key):
            calls = Counter()

            def get(row):
                calls[id(row)] += 1
                assert limit != 0 and calls[id(row)] <= allowed[id(row)]
                return key(row)
            return get

        first = counted(primary)
        second = first if secondary is primary else counted(secondary)
        actual = rank(rows, first, second, limit)
        expected = ordered[:limit]
        assert type(actual) is tuple and len(actual) == len(expected)
        assert all(a is b for a, b in zip(actual, expected))


p, s = itemgetter("p"), itemgetter("s")
a = {"p": "雪", "s": b"\x00"}
b = a.copy()
check((), p, s)
check((a,), p, s)
check((a, b, b, a), p, s)
check((a, {"p": "☀", "s": b"a"}, b, {"p": "雪", "s": b""}, a), p, s)

# Equal secondary keys straddle several cutoffs inside one primary group.
dense = tuple({"p": b"x", "s": (i * 7) % 5} for i in range(80))
check(dense, p, s)
check(({"p": b"a", "s": -1},) + dense + ({"p": b"z", "s": 9},), p, s)

wide = tuple({"p": ((i * 43) % 97 - 48) << 200, "s": str(i)} for i in range(97))
check(wide, p, s)
check(wide, p, p)
check(wide[::-1] + wide[::7] + (wide[0],), p, s)
check(tuple({"p": (i % 9 - 4) * (2**61 - 1), "s": "🌊" * (i % 3)}
            for i in range(45)), p, s)


class Opaque:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("row comparison")

    __lt__ = __eq__


opaque = tuple(Opaque() for _ in range(40))
check(opaque, lambda row: 0, lambda row: b"")


def unnecessary(row):
    raise AssertionError("secondary key requested for a singleton")


assert len(rank(wide, p, unnecessary, 3)) == 3
