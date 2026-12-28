"""Enumerate feasible shipments as an independent specification."""

from itertools import product

from workload import cases, compute, special


class Indexed:
    def __init__(self, row):
        self.row = row

    def __getitem__(self, key):
        assert type(key) is int and 0 <= key < 13
        return self.row[key]

    def __iter__(self):
        raise AssertionError("iteration over an indexed input")


def reference(row):
    (source, held, floor, dest, inbound, maximum, daily, carton, stack,
     mode, manual, days, packing) = row
    before = dest + inbound
    target = (manual, max(0, days * daily - before), max(0, maximum - before))[mode]
    size = (1, carton, carton * stack)[packing]
    sent = 0
    for candidate in range(size, source + 1, size):
        if source - candidate < held + floor or before + candidate > maximum:
            break
        if mode == 1:
            if sent >= target:
                break
        elif candidate > target:
            break
        sent = candidate
    return sent, sent // size, source - sent, before + sent, target - sent


def correct(value, expected):
    assert type(value) is tuple and len(value) == 5
    assert all(type(x) is int for x in value)
    assert value == expected


def check(rows):
    expected = tuple(map(reference, rows))
    result = special(rows, ())
    assert type(result) is tuple and len(result) == len(rows)
    for row, actual, want in zip(rows, result, expected):
        correct(actual, want)
        correct(compute(row), want)
        correct(compute(Indexed(row)), want)
    assert special(rows[::-1], ()) == expected[::-1]
    assert result == expected
    return result


def main():
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and list(data) == ["ordinary", "adverse"]
        assert cases(seed) == data
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and requests == ()
            for row in rows:
                assert type(row) is tuple and len(row) == 13
                assert all(type(x) is int and 0 <= x < 2**30 for x in row)
                assert row[7] and row[8] and row[9] <= 2 and row[12] <= 2
            answers = check(rows)
            if name == "ordinary":
                assert {r[9] for r in rows} == {0, 1, 2}
                assert {r[12] for r in rows} == {0, 1, 2}
                assert {a[4] > 0 for a in answers} == {False, True}
            else:
                for start in (0, 96):
                    assert len(set(answers[start:start + 96])) == 96
            if previous is not None:
                assert previous[name][0] != rows
            print(seed, name, len(rows), "previews checked")
        previous = data

    example = (100, 20, 10, 10, 5, 90, 8, 12, 4, 1, 40, 5, 1)
    assert compute(example) == (36, 3, 64, 51, -11)
    edges = tuple((27, 6, floor, 4, 3, maximum, daily, 4, 3, mode, limit, 3, pack)
                  for mode, pack, floor, maximum, daily, limit in product(
                      range(3), range(3), (0, 9, 25), (4, 7, 18, 19, 40),
                      (0, 3, 7), (0, 3, 12, 28)))
    check((example,) + edges + (example,))
    print(len(edges), "edge combinations checked")


if __name__ == "__main__":
    main()
