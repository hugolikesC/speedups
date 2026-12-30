from collections import Counter

from candidate import rank


class Opaque:
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        raise AssertionError("row comparison")

    __lt__ = __le__ = __gt__ = __ge__ = __eq__


def check(rows, first, second):
    n = len(rows)
    expected = sorted(rows, key=lambda row: (first(row), second(row)))

    def guarded(key):
        remaining = Counter(map(id, rows))

        def call(row):
            assert limit != 0
            remaining[id(row)] -= 1
            assert remaining[id(row)] >= 0
            return key(row)

        return call

    for limit in (None, 0, 1, 2, 3, 5, n // 8, n // 8 + 1, n // 2, n, n + 1, 10**100):
        a = guarded(first)
        b = a if first is second else guarded(second)
        result = rank(rows, a, b, limit)
        want = expected[:limit]
        assert type(result) is tuple and len(result) == len(want)
        assert all(actual is target for actual, target in zip(result, want))


def main():
    items = tuple(Opaque(i) for i in range(96))
    first = lambda row: row.value % 4 - 2
    second = lambda row: bytes([row.value % 3, 0])
    check((), first, second)
    check(items[:1], first, second)
    check(items[:7], first, second)
    check(items, first, second)
    check(items[::-1], lambda row: row.value << 150, second)
    check(items, lambda row: "雪" * (row.value % 3), lambda row: -(row.value << 140))
    check(items, lambda row: b"", lambda row: "")
    check(items, first, first)
    check(items[50:] + items[:50] + items[::4], lambda row: 0, second)

    # Distinct equal lists and repeated references straddle the cutoff.
    equal = tuple([i % 2, (i // 2) % 3] for i in range(72))
    check((equal[5],) + equal + equal[:8], lambda r: r[0], lambda r: r[1])


if __name__ == "__main__":
    main()
