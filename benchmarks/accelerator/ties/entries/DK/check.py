"""Reference comparisons for order, identity and callback use."""
from candidate import rank


def first(row):
    return row["first"]


def second(row):
    return row["second"]


def check(rows, major=first, minor=second):
    expected = sorted(rows, key=lambda row: (major(row), minor(row)))
    counts = {}
    for row in rows:
        counts[id(row)] = counts.get(id(row), 0) + 1

    def counted(key):
        budget = counts.copy()

        def call(row):
            assert limit != 0
            budget[id(row)] -= 1
            assert budget[id(row)] >= 0
            return key(row)

        return call

    for limit in (None, 0, 1, 2, 3, 4, 5, 8, 11, len(rows), 10**100):
        a = counted(major)
        b = a if major is minor else counted(minor)
        got = rank(rows, a, b) if limit is None else rank(rows, a, b, limit)
        want = expected[:limit]
        assert type(got) is tuple and len(got) == len(want)
        assert all(x is y for x, y in zip(got, want))


def run():
    check(())
    check((dict(first=0, second=""),))
    pairs = ((1, b"k"), (-1, b"z"), (-1, b"a"), (1, b"k"),
             (-1, b"a"), (10**100, b""), (1, b"\x00"), (1, b"k"))
    items = tuple(dict(first=a, second=b) for a, b in pairs)
    rows = items + (items[2], items[0])
    check(rows)
    check(rows, second, first)
    check(rows, first, first)

    # Distinct equal dictionaries and repeated references cross the cutoff.
    ties = tuple(dict(first="雪", second=-10**90) for _ in range(29))
    check((ties[5],) + ties + (ties[5],))
    mixed = tuple(dict(first="leaf", second=(i * 13) % 7) for i in range(71))
    check(mixed)
    check(mixed, second, first)
    check((dict(first="a", second=9),) + mixed + (dict(first="z", second=0),))

    # The first group is a singleton. The last group is outside the prefix.
    data = tuple(dict(first=a, second=b) for a, b in
                 (("z", 0), ("b", 5), ("a", 8), ("b", 3), ("b", 3)))

    def needed(row):
        assert first(row) == "b"
        return second(row)

    got = rank(data, first, needed, 2)
    assert len(got) == 2 and got[0] is data[2] and got[1] is data[3]


if __name__ == "__main__":
    run()
