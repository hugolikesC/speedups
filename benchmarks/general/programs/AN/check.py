"""Run the common trials and independent oracles, including boundary cases."""

from itertools import combinations, product

import trial


def _room_oracle(row):
    bookings = list(zip(row[::2], row[1::2]))
    ends = []
    result = [None] * len(bookings)
    for i in sorted(range(len(bookings)), key=lambda j: (bookings[j][0], j)):
        start, stop = bookings[i]
        if not ends or min(ends) > start:
            result[i] = len(ends)
            ends.append(stop)
        else:
            room = ends.index(min(ends))
            result[i] = room
            ends[room] = stop
    return tuple(result)


def _mask_oracle(tile):
    return bytes(255 * (sum(tile[i] - tile[i + j] for j in (-8, 1, 8, -1)) >= 32)
                 for i in range(64) if 0 < i // 8 < 7 and 0 < i % 8 < 7)


def _paths():
    for down in combinations(range(10), 5):
        path = [0]
        for j in range(10):
            path.append(path[-1] + (6 if j in down else 1))
        yield tuple(path)


def _validate(obj, depth=0):
    assert depth <= 12
    if type(obj) is tuple:
        for item in obj:
            _validate(item, depth + 1)
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    elif type(obj) is str:
        assert obj.isascii()
    else:
        assert type(obj) in (bytes, bool, type(None))


def _check(payload, oracles, saved):
    name, rows = payload
    expected = tuple(map(oracles[name], rows))
    _validate(payload)
    for method in (trial.strong, trial.optimized, trial.direct):
        got = method(payload)
        _validate(got)
        assert got == expected
        assert len(repr(got)) < 2**20
        saved.append((got, expected))
    # Count solver invocations separately from the three public implementations.
    calls = []
    solve, weight = trial._operation(name)

    def counted(x):
        calls.append(x)
        return solve(x)

    assert trial._shift_memo(rows, counted, weight) == expected
    assert len(calls) <= len(set(rows))
    return len(rows), len(set(rows)), len(calls)


def main():
    paths = tuple(_paths())
    assert len(paths) == 252

    def toll_oracle(grid):
        return min(sum(grid[i] for i in path) for path in paths)

    oracles = {"rooms": _room_oracle, "stencil": _mask_oracle, "toll": toll_oracle}
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    prior = None
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        if prior:
            assert all(cases[key] != prior[key] for key in cases)
        for case, payload in cases.items():
            assert len(repr(payload)) < 2**20
            print(seed, case, *_check(payload, oracles, saved))
        prior = cases

    for name in oracles:
        _check((name, ()), oracles, saved)
    # Every triple of valid intervals on four ticks, including equal starts,
    # equal ends, touching boundaries and translations to the upper extreme.
    rows = [b'']
    for group in product(tuple(combinations(range(4), 2)), repeat=3):
        for shift in (0, 252):
            rows.append(bytes(t + shift for pair in group for t in pair))
    _check(("rooms", tuple(rows)), oracles, saved)
    for name, n in (("stencil", 64), ("toll", 36)):
        rows = [bytes([v]) * n for v in (255, 0, 1, 254)]
        rows.extend(bytes((i * 17 + shift) % 256 for i in range(n))
                    for shift in range(48))
        rows.extend(bytes([0, 255]) * (n // 2) for _ in range(3))
        # First interior pixel exactly at the threshold, then one step below.
        if n == 64:
            rows.extend(bytes(9) + bytes([v]) + bytes(54) for v in (8, 7))
        _check((name, tuple(rows + rows[::-1])), oracles, saved)

    assert all(got == expected for got, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
