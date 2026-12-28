"""Independent sheet-by-sheet simulation and input-contract checks."""

from itertools import product

from workload import cases, compute, special


class IndexedRow:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 11
        return self.fields[i]

    def __iter__(self):
        raise AssertionError("Row iteration")

    def __eq__(self, other):
        raise AssertionError("Row comparison")


def reference(row):
    state, target, done, stock, per_sheet, seconds, setup, window, _, _, _ = row
    used = good = spare = 0
    elapsed = setup if state == 1 else 0
    if state in (1, 2):
        while used < stock and done < target and elapsed + seconds <= window:
            used += 1
            elapsed += seconds
            credit = min(target - done, per_sheet)
            good += credit
            spare += per_sheet - credit
            done += credit
    return used, good, spare, elapsed if used else 0


def run(rows):
    want = tuple(map(reference, rows))
    for results in (tuple(map(compute, rows)),
                    tuple(compute(IndexedRow(r)) for r in rows),
                    special(rows, ())):
        assert type(results) is tuple and results == want
        for ans in results:
            assert type(ans) is tuple and all(type(x) is int for x in ans)
    return results, want


def edges():
    # Positive windows even on held orders test the status rule independently.
    tests = []
    for state, done, stock, pieces, window in product(
            range(4), (0, 4, 5, 8, 9), (0, 1, 2, 10), (1, 4, 11),
            (0, 6, 7, 8, 29, 30, 36, 37, 43, 44, 100)):
        tests.append((state, 9, done, stock, pieces, 7, 30, window, 100, 1, 3))
    tests.append((1, 9, 0, 8, 4, 7, 0, 21, 101, 1, 0))
    run(tuple(tests))
    assert compute((1, 19, 2, 5, 6, 20, 60, 120, 102, 2, 4)) == (3, 17, 1, 120)
    assert run(())[0] == ()
    return len(tests)


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    print("Edge rows", edges())
    saved = []
    first = cases(1)
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and requests == ()
            if seed == 2:
                assert rows != first[name][0]
            for row in rows:
                assert type(row) is tuple and len(row) == 11
                assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
                assert 0 <= row[0] <= 3 and 0 <= row[2] <= row[1]
                assert row[3] >= 0 and row[4] > 0 and row[5] > 0
                assert row[6] >= 0 and row[7] >= 0
            active = sum(row[0] in (1, 2) for row in rows)
            assert active == (24 if name == "ordinary" else 432)
            result, expected = run(rows)
            saved.append((result, expected))
            run(tuple(reversed(rows)))
            print(seed, name, len(rows), "orders,", active, "eligible,",
                  sum(x[0] > 0 for x in result), "productive")
    assert all(got == expected for got, expected in saved)
    print("All plans matched the simulation.")


if __name__ == "__main__":
    main()
