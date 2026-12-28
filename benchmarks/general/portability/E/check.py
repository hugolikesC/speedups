"""Independent minute-by-minute checks of the room calendar export."""

from workload import cases, compute, special


class Indexed:
    """Expose only integer subscripts, as a caller tracking field access could."""

    def __init__(self, values):
        self.values = values

    def __getitem__(self, index):
        if type(index) is not int or not 0 <= index < 13:
            raise AssertionError("expected a valid integer column")
        return self.values[index]

    def blocked(self, *args):
        raise AssertionError("only subscripts are available")

    __iter__ = __len__ = __bool__ = __eq__ = __ne__ = __hash__ = blocked


def reference(row):
    (_, _, _, _, status, start, end, prep, reset, opens, closes,
     guests, seats) = row
    if status == 0:
        return (0,) * 6
    if status == 2:
        return status, opens, closes, 0, 0, 0
    early = late = 0
    first = last = None
    for minute in range(start - prep, end + reset):
        if minute < opens:
            early += 1
        elif minute >= closes:
            late += 1
        else:
            if first is None:
                first = minute
            last = minute + 1
    if first is None:
        first = last = opens if early else closes
    return status, first, last, early, late, max(0, guests - seats)


def exact(answer, expected):
    assert type(answer) is tuple and len(answer) == 6
    assert all(type(x) is int for x in answer)
    assert answer == expected, (answer, expected)


def verify(rows, requests):
    expected = tuple(map(reference, rows))
    result = special(rows, requests)
    assert type(result) is tuple and len(result) == len(rows)
    for row, want, got in zip(rows, expected, result):
        exact(got, want)
        exact(compute(row), want)
        exact(compute(Indexed(row)), want)
    return result, expected


def check_export(payload):
    assert type(payload) is tuple and len(payload) == 2
    rows, requests = payload
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    assert tuple(sorted(rows, key=lambda r: (r[0], r[1], r[2], r[5]))) == rows
    rooms = {}
    recurring = {}
    for row in rows:
        assert type(row) is tuple and len(row) == 13
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        (dept, day, room, series, kind, start, end, prep, reset, opens,
         closes, people, seats) = row
        assert 1 <= dept <= 24 and 0 <= day <= 18 and day % 7 < 5
        assert room in (1, 2) and series >= 0 and people >= 0 and seats > 0
        assert 0 <= opens < closes <= 1440 and prep >= 0 and reset >= 0
        assert 0 <= start - prep <= start < end <= end + reset <= 1440
        facts = opens, closes, seats
        assert rooms.setdefault((dept, room), facts) == facts
        if series:
            recurring.setdefault(series, []).append(row)
    assert {r[0] for r in rows} == set(range(1, 25))
    assert {r[4] for r in rows} == {0, 1, 2}
    assert len(recurring) == 8
    for group in recurring.values():
        assert len(group) == 3
        first = group[0]
        assert first[4] == 1
        for week, row in enumerate(group):
            assert row == (first[0], first[1] + week * 7) + first[2:]
    return verify(rows, requests)


def edges():
    # All positive booking and opening intervals within a six-minute day.
    # Shrink the meeting itself so preparation and reset recover the chosen span.
    intervals = [(a, b) for a in range(6) for b in range(a + 1, 7)]
    for a, b in intervals:
        prep, reset = (b - a - 1) // 2, (b - a - 1) // 3
        for lo, hi in intervals:
            yield (1, 0, 1, 0, 1, a + prep, b - reset, prep, reset,
                   lo, hi, b, hi)
    yield 1, 7, 1, 0, 1, 30, 1420, 30, 20, 480, 1020, 16, 10
    yield 1, 7, 1, 0, 0, 30, 1420, 30, 20, 480, 1020, 16, 10
    yield 1, 7, 1, 0, 2, 0, 1440, 0, 0, 480, 1020, 0, 10
    yield 1, 7, 1, 0, 1, 0, 1440, 0, 0, 0, 1440, 10, 10


def main():
    if not __debug__:
        raise RuntimeError("enable assertions for these checks")
    saved = []
    first = None
    count = 0
    for seed in (1, 2):
        exports = cases(seed)
        assert type(exports) is dict and tuple(exports) == ("ordinary", "adverse")
        assert cases(seed) == exports
        if first is not None:
            assert all(first[k] != exports[k] for k in exports)
        first = exports
        for payload in exports.values():
            saved.append(check_export(payload))
            count += len(payload[0])
    rows = tuple(edges())
    saved.append(verify(rows, ()))
    saved.append(verify(rows[::-1] + rows[-4:], ()))
    assert saved[-2][0][-4:] == (
        (1, 480, 1020, 480, 420, 6), (0, 0, 0, 0, 0, 0),
        (2, 480, 1020, 0, 0, 0), (1, 0, 1440, 0, 0, 0),
    )
    for got, expected in saved:
        assert got == expected
    print("OK", count, "generated entries and", len(rows),
          "edge cases including reordered and repeated checks")


if __name__ == "__main__":
    main()
