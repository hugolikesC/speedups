"""Check both transfer plans against a descending search for a legal pick."""

from itertools import product

from workload import cases, compute, special


class Fields:
    """Expose only individual nonnegative integer subscripts."""
    __slots__ = ("_data",)
    __iter__ = None

    def __init__(self, row):
        self._data = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 10
        return self._data[i]

    def __eq__(self, other):
        raise AssertionError("row comparison")


def reference(row):
    _, _, shelf, incoming, low, goal, stock, held, size, split = row
    pending = shelf + incoming
    wanted = goal - pending if pending <= low else 0
    for shipped in range(wanted, -1, -1):
        if shipped + held <= stock and (split or shipped % size == 0):
            return (shipped // size, shipped % size, wanted - shipped)
    raise AssertionError("a zero shipment must be feasible")


def verify(rows, requests):
    assert type(requests) is tuple and requests == ()
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 10
        assert all(type(x) is int and 0 <= x < 2**30 for x in row)
        assert row[4] < row[5] and row[7] <= row[6]
        assert row[8] > 0 and row[9] in (0, 1)
    expected = tuple(map(reference, rows))
    for actual in (tuple(map(compute, rows)),
                   tuple(compute(Fields(row)) for row in rows),
                   special(rows, requests)):
        assert type(actual) is tuple and len(actual) == len(expected)
        for i, (got, want) in enumerate(zip(actual, expected)):
            assert type(got) is tuple and len(got) == 3
            assert all(type(x) is int for x in got)
            assert got == want, (i, rows[i], got, want)
    return expected


def edge_rows():
    # Vary shelf, inbound, trigger, target, inventory, carton and split policy.
    grid = product(range(4), (0, 1), (0, 2), (4, 7),
                   ((0, 0), (5, 5), (7, 1), (8, 0)), (1, 2, 5), (0, 1))
    return tuple((i, 2 * pack + split, shelf, due, low, goal, stock, held, pack, split)
                 for i, (shelf, due, low, goal, (stock, held), pack, split)
                 in enumerate(grid, 1))


def main():
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, payload in data.items():
            assert type(payload) is tuple and len(payload) == 2
            if previous is not None:
                assert payload != previous[name]
            answers = verify(*payload)
            rows = payload[0]
            assert len({row[:2] for row in rows}) == len(rows) == 384
            assert len({row[1] for row in rows}) == 6
            assert any(c for c, _, _ in answers) and any(u for _, u, _ in answers)
            assert any(missing for _, _, missing in answers)
            if name == "ordinary":
                assert any(r[2] <= r[4] < r[2] + r[3] for r in rows)
                assert (0, 0, 0) in answers
            else:
                assert all(r[2] <= r[4] and r[3] == 0 for r in rows)
                assert (0, 0, 0) not in answers
        previous = data
    verify(edge_rows(), ())

    # At the reorder point, the same balance can give different shortfalls.
    example = ((1, 1, 3, 2, 5, 12, 12, 4, 4, 1),
               (1, 2, 3, 2, 5, 12, 12, 4, 4, 0))
    top = 2**30 - 1
    large = tuple((i, i, top - i, i - 1, top - 1, top, top, top - i, i, i % 2)
                  for i in range(2, 128))
    assert verify(example + large, ())[:2] == ((1, 3, 0), (1, 0, 3))
    print("PASS both snapshots for seeds 1 and 2, boundary grid and large counts")


if __name__ == "__main__":
    main()
