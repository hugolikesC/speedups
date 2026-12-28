"""Check both ticket streams using an independent fare calculation."""

from collections import Counter

from workload import cases, compute, special


def reference(row):
    _, a, b, za, zb, kind, base, rate, width, cap, adults, concessions = row
    # Walk the additional fare boundaries instead of dividing the trip.
    boundaries = ()
    if kind == 1:
        boundaries = range(width, abs(b - a), width)
    elif kind == 2:
        boundaries = range(min(za, zb), max(za, zb))
    price = base
    for _ in boundaries:
        price = min(price + rate, cap)
    half = next(p for p in range(0, price + 1, 5) if 2 * p >= price)
    return price, half, sum([price] * adults + [half] * concessions)


def same(value, expected):
    assert type(value) is type(expected), (value, expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for item, target in zip(value, expected):
            same(item, target)
    else:
        assert value == expected, (value, expected)


class Indexed:
    """Offer just indexed field access and record which fields were read."""
    __hash__ = None
    __iter__ = None

    def __init__(self, row):
        self.row = row
        self.reads = set()

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 12
        self.reads.add(index)
        return self.row[index]


def check_answers(rows):
    expected = tuple(map(reference, rows))
    same(tuple(map(compute, rows)), expected)
    same(special(rows, ()), expected)
    for row, answer in zip(rows, expected):
        view = Indexed(row)
        same(compute(view), answer)
        forbidden = ({1, 2, 3, 4, 7, 8, 9}, {3, 4}, {1, 2, 8})[row[5]]
        assert view.reads.isdisjoint(forbidden)


def edges():
    # Flat rounding, exact and partial stages, caps, and zone crossings.
    examples = (
        ((1, 5, 2, 1, 0, 0, 205, 0, 0, 205, 0, 2), (205, 105, 210)),
        ((2, 7, 3, 2, 1, 1, 190, 35, 4, 300, 2, 0), (190, 95, 380)),
        ((2, 3, 8, 1, 2, 1, 190, 35, 4, 300, 1, 1), (225, 115, 340)),
        ((2, 20, 3, 5, 1, 1, 190, 35, 4, 300, 1, 2), (300, 150, 600)),
        ((3, 1, 4, 0, 0, 2, 205, 45, 0, 320, 3, 1), (205, 105, 720)),
        ((3, 13, 4, 2, 0, 2, 205, 45, 0, 320, 1, 2), (295, 150, 595)),
        ((3, 1, 18, 0, 4, 2, 205, 45, 0, 320, 0, 1), (320, 160, 160)),
    )
    for row, expected in examples:
        same(reference(row), expected)
    rows = tuple(row for row, _ in examples)
    check_answers(rows + rows[::-1] + rows[:1])


def validate(payload):
    assert type(payload) is dict
    same(tuple(payload), ("ordinary", "adverse"))
    for pair in payload.values():
        assert type(pair) is tuple and len(pair) == 2
        rows, requests = pair
        same(requests, ())
        assert type(rows) is tuple and 128 <= len(rows) <= 768
        for row in rows:
            assert type(row) is tuple and len(row) == 12
            assert all(type(v) is int and -(2**30) <= v < 2**30 for v in row)
            d, a, b, za, zb, kind, base, rate, width, cap, n, m = row
            assert 1 <= d <= 32 and a != b and min(a, b, za, zb) >= 0
            assert kind in (0, 1, 2) and 150 <= base <= 300
            assert (30 <= rate <= 70) if kind else (rate == 0)
            assert (3 <= width <= 6) if kind == 1 else (width == 0)
            assert (100 <= cap - base <= 250) if kind else (cap == base)
            assert base % 5 == rate % 5 == cap % 5 == 0
            assert n >= 0 and m >= 0 and 1 <= n + m <= 4
        assert {row[5] for row in rows} == {0, 1, 2}
        check_answers(rows)

    # Recover the network from the terminal charts. Check the interleaved
    # quotes against the same stop order, zone boundaries and local tariffs.
    quotes, charts = payload["ordinary"][0], payload["adverse"][0]
    tariffs = {}
    zones = {d: [0] for d in range(1, 33)}
    for row in charts:
        d, start, end, za, zb = row[:5]
        assert (start, za, end) == (0, 0, len(zones[d]))
        assert zb - zones[d][-1] in (0, 1) and row[-2:] == (1, 0)
        zones[d].append(zb)
        assert tariffs.setdefault(d, row[5:10]) == row[5:10]
    volumes = Counter(row[0] for row in quotes)
    for d, line in zones.items():
        assert 14 <= len(line) <= 24
        assert (volumes[d] == 64) if d <= 3 else (8 <= volumes[d] <= 14)
    for row in quotes:
        d, start, end, za, zb = row[:5]
        assert (za, zb) == (zones[d][start], zones[d][end])
        assert row[5:10] == tariffs[d]


def main():
    edges()
    first = cases(1)
    second = cases(2)
    for seed, payload in ((1, first), (2, second)):
        validate(payload)
        same(tuple(cases(seed).items()), tuple(payload.items()))
        print("Checked seed", seed, "with", len(payload["ordinary"][0]),
              "quotes and", len(payload["adverse"][0]), "chart rows")
    assert all(first[key][0] != second[key][0] for key in first)
    print("All ticket quotes and stream checks passed.")


if __name__ == "__main__":
    main()
