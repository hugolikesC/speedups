from collections import Counter
from operator import itemgetter

from candidate import rank


def check(rows, first, second):
    expected = sorted(rows, key=lambda x: (first(x), second(x)))
    available = Counter(map(id, rows))

    def watch(key):
        calls = Counter()

        def measured(row):
            calls[id(row)] += 1
            assert limit != 0 and calls[id(row)] <= available[id(row)]
            return key(row)

        return measured

    for limit in (None, 0, 1, 2, 3, 4, 7, 16, 64, 65, len(rows), 10**100):
        p = watch(first)
        s = p if first is second else watch(second)
        actual = rank(rows, p, s, limit)
        want = expected[:limit]
        assert type(actual) is tuple and len(actual) == len(want)
        assert all(a is b for a, b in zip(actual, want))


p, s = itemgetter("p"), itemgetter("s")
check((), p, s)
check(({"p": -1, "s": b""},), p, s)

# Earlier boundary ties are displaced. The last row wins within the final tie.
rows = tuple({"p": n, "s": bytes([i % 4])} for i, n in enumerate(
    (9, 9, 9, 9, 9, 8, 8, 8, 8, 7, 7, 7, 6, 5, 7, 9, 7, 7, 7, 7)
))
rows += (rows[10], dict(rows[10]), rows[10], {"p": 7, "s": b""})
check(rows, p, s)
check(rows, s, p)
check(rows, p, p)

# Equal dictionaries remain distinct, even when other references repeat.
ties = tuple({"p": "雪", "s": 0} for _ in range(32))
check(ties + (ties[0], ties[1]), p, s)
check(tuple({"p": (i - 128) * 10**150, "s": "é"} for i in range(256, -1, -1)), p, s)
mixed = tuple({"p": ("é", "e\u0301", "🌙", "雪")[i % 4], "s": -i % 11}
              for i in range(260))
check(mixed, p, s)
check(mixed, s, p)


class Opaque:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared payloads")

    __lt__ = __eq__


check(tuple(Opaque() for _ in range(24)), lambda row: b"x", lambda row: "same")
