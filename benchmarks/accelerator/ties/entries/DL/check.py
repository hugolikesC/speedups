"""Small deterministic identity, stability and callback checks."""

from itertools import product

from candidate import rank


class Opaque(dict):
    def __eq__(self, other):
        raise AssertionError("row comparison")

    __lt__ = __eq__


def check(rows, limit, *, skip_secondary=False):
    expected = tuple(sorted(rows, key=lambda r: (r["p"], r["s"]))[:limit])
    counts = {}
    for row in rows:
        counts[id(row)] = counts.get(id(row), 0) + 1

    def tracked(field):
        remaining = counts.copy()

        def read(row):
            assert limit != 0
            assert field != "s" or not skip_secondary
            remaining[id(row)] -= 1
            assert remaining[id(row)] >= 0
            return row[field]

        return read

    result = rank(rows, tracked("p"), tracked("s"), limit)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(got is want for got, want in zip(result, expected))


def make(p, s):
    return {"p": p, "s": s, "payload": [[]]}


def exercise(rows, **options):
    for limit in (None, 0, 1, 2, 3, len(rows), 10**100):
        check(rows, limit, **options)


def main():
    exercise(())
    exercise((make(9, "one"),))
    a, b = make(-1, b"same"), make(-1, b"same")
    exercise((a, b, b, a, b, a))
    exercise((a, make(-1, b"z"), b, make(-2, b"x"), a, make(-1, b"a")))
    exercise(tuple(Opaque(make(0, "tie")) for _ in range(8)))
    exercise(tuple(make(i, "unused") for i in range(19, -1, -1)), skip_secondary=True)
    check(tuple(make(i, "unused") for i in (1, 2, 9, 9, 9)), 2, skip_secondary=True)
    exercise(tuple(make("α" * 30 + str(i % 2), (-1)**i * (1 << i))
                   for i in range(42, -1, -1)))
    exercise(tuple(make(b"\0" + bytes([i % 3]), "x" * (i % 5))
                   for i in range(21)))
    for keys in product(((0, 0), (0, 1), (1, 0), (1, 1)), repeat=4):
        exercise(tuple(make(p, s) for p, s in keys))

    rows = tuple(make(i % 2, None) for i in range(12))
    seen = set()

    def shared(row):
        assert id(row) not in seen
        seen.add(id(row))
        return row["p"]

    got = rank(rows, shared, shared, 3)
    assert len(got) == 3 and all(got[i] is rows[2 * i] for i in range(3))


if __name__ == "__main__":
    main()
