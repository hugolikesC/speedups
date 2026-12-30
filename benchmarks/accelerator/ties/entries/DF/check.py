from candidate import rank


def same(got, want):
    assert type(got) is tuple and len(got) == len(want)
    assert all(a is b for a, b in zip(got, want))


def exercise(rows):
    expected = sorted(rows, key=lambda row: (row[0], row[1]))
    for limit in (None, 10**100, *range(len(rows) + 2)):
        primary_calls, secondary_calls = [], []

        def primary(row):
            primary_calls.append(row)
            return row[0]

        def secondary(row):
            secondary_calls.append(row)
            return row[1]

        same(rank(rows, primary, secondary, limit), expected[:limit])
        if limit == 0:
            assert not primary_calls and not secondary_calls
        for row in rows:
            count = sum(x is row for x in rows)
            for calls in (primary_calls, secondary_calls):
                assert sum(x is row for x in calls) <= count


class Opaque(list):
    def __eq__(self, other):
        raise AssertionError("compared rows")

    __lt__ = __eq__


exercise(())
exercise(([0, b""],))
x, y = [1, "tie"], [1, "tie"]
exercise((x, y, x, y, [1, "tie"]))
exercise(([b"z", -1], [b"", 7], [b"a", 7], [b"a", -10**100],
          [b"", 7], [b"a", 7], [b"a", -10**100], [b"z", 0]))
exercise(tuple(Opaque([p, s]) for p, s in (
    ("雪", b"x"), ("", b"z"), ("雪", b"a"), ("a", b"\xff"),
    ("a", b"\x00"), ("雪", b"a"), ("a", b""), ("雪", b"z")
)))
exercise(tuple([i * 10**75, str(i)] for i in range(7, -1, -1)))


# The only contributing tie spans the cutoff. Its last member wins.
rows = ([2, 0], [1, 5], [0, 8], [1, 2], [2, 1], [1, 1])
seen = []


def second(row):
    seen.append(row[1])
    return row[1]


same(rank(rows, lambda r: r[0], second, 2), (rows[2], rows[5]))
assert sorted(seen) == [1, 2, 5]
seen.clear()
same(rank(rows, second, second), sorted(rows, key=lambda r: r[1]))
assert len(seen) == len(rows)
