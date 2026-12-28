"""Check deterministic addresses, orientation policy and batch restoration."""

from math import prod

import application


def oracle(item):
    slot, shelf, carton, rule = item.split("/")
    limits = tuple(map(int, shelf.split("x")))
    sides = tuple(map(int, carton.split("x")))
    assert len(limits) == len(sides) == 3 and min(limits + sides) > 0
    # Permitted original axis indices in the tie-breaking order.
    turns = {"F": ("012",), "U": ("012", "102"),
             "R": ("012", "021", "102", "120", "201", "210")}
    alternatives = []
    for turn in turns[rule]:
        dims = tuple(sides[int(i)] for i in turn)
        grid = tuple(a // b for a, b in zip(limits, dims))
        alternatives.append((prod(grid), grid, dims))
    count, grid, dims = max(alternatives, key=lambda entry: entry[0])
    if count == 0:
        return slot + "/HOLD"
    return "/".join((slot, str(count), "x".join(map(str, grid)),
                     "x".join(map(str, dims))))


def check_batch(rows):
    expected = tuple(map(application.convert, rows))
    actual = application.fast(rows)
    assert type(actual) is tuple and len(actual) == len(rows)
    for result, value in zip(actual, expected):
        assert type(result) is type(value) is str
        assert len(result) <= 128 and result == value


def generated(seed):
    large = application.unique(seed, 8192)
    for n in (0, 1, 3, 57, 1024, 8191, 8192):
        rows = application.unique(seed, n)
        assert type(rows) is tuple and len(rows) == n
        assert rows == large[:n] == application.unique(seed, n)
        assert len(set(rows)) == n
        assert len({x[:9] for x in rows}) == n
        for x in rows:
            assert type(x) is str and x.isascii() and x.isprintable()
            assert 1 <= len(x) <= 96 and x[9] == "/"
        check_batch(rows)
    for row in large:
        assert application.convert(row) == oracle(row), row
    return large


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand = {
        "A01-001-B/900x500x450/300x250x150/F": "A01-001-B/18/3x2x3/300x250x150",
        "A01-001-C/1200x600x500/200x200x400/R": "A01-001-C/18/6x3x1/200x200x400",
        "B15-019-D/900x400x350/420x300x360/U": "B15-019-D/HOLD",
        "B15-019-D/900x400x350/420x300x360/R": "B15-019-D/2/2x1x1/420x360x300",
        "C10-005-B/900x500x450/480x320x220/U": "C10-005-B/4/2x1x2/320x480x220",
        "D14-031-A/900x500x450/480x320x220/U": "D14-031-A/4/2x1x2/320x480x220",
    }
    for row, expected in hand.items():
        assert application.convert(row) == expected == oracle(row), row
    assert application.fast(tuple(hand)) == tuple(hand.values())
    first, second = generated(1), generated(2)
    assert first[0] == tuple(hand)[0] and second[0] == tuple(hand)[1]
    check_batch(first[::-1])
    check_batch(second[1::2] + second[::2])
    check_batch(first[:1] * 256)
    check_batch(first[5:8] * 11 + second[:24] + first[7:2:-1])
    mixed = tuple(x for pair in zip(first, second) for x in pair)
    check_batch(mixed[::3] + mixed[1000:500:-1] + mixed[:4] * 31)
    check_batch(tuple(reversed(hand)) + tuple(hand) + tuple(hand))
    print("PASS two full address sets, hand labels, permutations and mixed repeats")


if __name__ == "__main__":
    main()
