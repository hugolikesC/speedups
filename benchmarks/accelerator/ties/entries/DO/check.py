"""Deterministic identity, ordering and callback checks."""

from collections import Counter
from itertools import product

from candidate import rank


def make_rows(pairs):
    return tuple({"p": p, "s": s, "payload": []} for p, s in pairs)


def same_objects(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(x is y for x, y in zip(actual, expected))


def check(rows):
    occurrences = Counter(map(id, rows))
    sizes = Counter(row["p"] for row in rows)
    ordered = sorted(rows, key=lambda row: (row["p"], row["s"]))
    for limit in (None, 10**100, *range(len(rows) + 2)):
        calls, refinements = Counter(), Counter()

        def primary(row):
            calls[id(row)] += 1
            return row["p"]

        def secondary(row):
            refinements[id(row)] += 1
            return row["s"]

        expected = tuple(ordered[:limit])
        same_objects(rank(rows, primary, secondary, limit), expected)
        assert calls == (occurrences if limit != 0 and len(rows) > 1 else Counter())
        needed = {row["p"] for row in expected if sizes[row["p"]] > 1}
        assert refinements == Counter(id(row) for row in rows if row["p"] in needed)


def main():
    check(())
    check(make_rows([(7, "solo")]))
    check(make_rows([(1, b"same")] * 6))
    check(make_rows((i, -i) for i in range(8)))
    check(make_rows((i, -i) for i in reversed(range(8))))
    for pattern in product(range(3), repeat=4):
        check(make_rows(zip(pattern, ("b", "b", "z", "a"))))

    big = 10**150
    check(make_rows([(big, "é"), (-big, "a"), (7, ""), (big, "Ω"), (0, "z")]))
    check(make_rows([(b"x", "a"), (b"x\0", "x"), (b"x", ""), (b"", "Ω")]))
    check(make_rows((i, b"x") for i in (4, 5, 1, 2, 3, 0, 6, 7, 8, 9, 9)))
    rows = make_rows([("β", 9), ("a", 1), ("β", -big), ("β", 9), ("γ", 2),
                      ("a", -1), ("γ", -4), ("z", 0), ("a", 1)])
    rows += (rows[0], rows[1])
    check(rows)

    calls = Counter()

    def same(row):
        calls[id(row)] += 1
        return row["p"]

    for limit in (0, 1, 4, None):
        calls.clear()
        expected = tuple(sorted(rows, key=lambda row: row["p"])[:limit])
        same_objects(rank(rows, same, same, limit), expected)
        assert calls == (Counter(map(id, rows)) if limit != 0 else Counter())


if __name__ == "__main__":
    main()
