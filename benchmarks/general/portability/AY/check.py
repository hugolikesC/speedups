"""Differential checks for stream shape, access discipline and tariff boundaries."""

from workload import cases, compute, special


def reference(row):
    _, _, mode, zone, grams, a, b, c, rural, signed = row
    if grams > 30000 or a > 120 or 2 * (a + b + c) - a > 300:
        return (2, 0, 0)
    if mode == 0 and (grams > 10000 or any(x > y for x, y in zip((a, b, c), (60, 40, 35)))):
        return (1, 0, 0)

    # Express mass and volume in the same units before rounding once.
    size = 5 * grams
    if mode:
        size = max(size, a * b * c)
    units = -(-size // 2500)
    # Rates expressed as an intercept plus a per-unit price from unit one.
    intercept = (225, 336, 552)[mode] + (25, 54, 78)[mode] * zone
    rate = (15, 14 + zone, 23 + 2 * zone)[mode]
    extras = 260 * rural + 120 * signed if mode else 0
    return (0, units, intercept + units * rate + extras)


class IndexOnly:
    def __init__(self, row):
        self.data = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 10
        return self.data[i]

    def forbidden(self, *args):
        raise AssertionError("only integer indexing is allowed")

    __iter__ = __len__ = __hash__ = __eq__ = forbidden


def exact(answer, expected):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected


def check_rows(rows):
    wanted = tuple(map(reference, rows))
    actual = special(rows, ())
    assert type(actual) is tuple and len(actual) == len(rows)
    for row, expected, answer in zip(rows, wanted, actual):
        exact(compute(row), expected)
        exact(compute(IndexOnly(row)), expected)
        exact(answer, expected)
    return actual, wanted


def check_manifest(payload):
    assert type(payload) is tuple and len(payload) == 2
    rows, requests = payload
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and requests == ()
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 10
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        number, rev, service, zone, grams, a, b, c, remote, sign = row
        assert service in (0, 1, 2) and 1 <= zone <= 5
        assert grams > 0 and a >= b >= c > 0
        assert remote in (0, 1) and sign in (0, 1)
        assert service or (not remote and not sign)
        assert rev in (0, 1)
        if rev:
            old = rows[i - 1]
            assert i > 0 and old[:2] == (number, 0)
            assert (zone != old[3]) != (grams != old[4])
        else:
            assert number == (rows[i - 1][0] + 1 if i else 1)
    assert any(r[1] for r in rows)
    actual, wanted = check_rows(rows)
    assert {r[0] for r in actual} == {0, 1, 2}
    assert any(r[1] and actual[i] != actual[i - 1] for i, r in enumerate(rows))
    return actual, wanted


def main():
    saved = []
    first = cases(1)
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, payload in data.items():
            if seed == 2:
                assert first[name] != payload
            saved.append(check_manifest(payload))

    boxes = ((1, 1, 1), (25, 10, 10), (26, 10, 10), (60, 40, 35),
             (61, 40, 35), (60, 41, 35), (60, 40, 36), (120, 50, 40),
             (120, 51, 40), (121, 20, 10))
    edge = tuple((1, 0, mode, zone, grams, *box, flags // 2, flags % 2)
                 for mode in range(3) for zone in (1, 5)
                 for flags in range(4 if mode else 1)
                 for box in boxes for grams in (1, 500, 501, 10000, 10001, 30000, 30001))
    check_rows(())
    check_rows(edge + (edge[-1], edge[0]))
    check_rows((edge[0], edge[0]))
    assert all(actual == wanted for actual, wanted in saved)
    print("OK")


if __name__ == "__main__":
    main()
