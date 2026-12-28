"""Independent checks for storefront price cards."""

from workload import cases, compute, special


class IndexOnly:
    """Fail if the row operation relies on the tuple interface."""

    def __init__(self, row):
        self.data = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 9
        return self.data[i]

    def __iter__(self):
        raise AssertionError("row iteration")

    def __len__(self):
        raise AssertionError("row length")

    def __eq__(self, other):
        raise AssertionError("row comparison")


def reference(row):
    _, listed, on_hand, reserved, units, base, fixed, rate, floor = row
    if listed == 0:
        return (0, 0, 0)
    if on_hand < reserved + units:
        return (1, base, 0)
    cents, fraction = divmod(base * rate, 10000)
    percentage_price = base - cents - int(fraction >= 5000)
    candidates = [base, percentage_price]
    if fixed != 0:
        candidates.append(fixed)
    chosen = max(floor, min(candidates))
    return (2, chosen, base if chosen != base else 0)


def validate(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        sku, listed, stock, held, units, base, fixed, rate, floor = row
        assert sku >= 0 and listed in (0, 1) and 0 <= held <= stock and units > 0
        assert 1 <= floor <= base and 0 <= fixed <= base and 0 <= rate <= 10000
    expected = tuple(reference(row) for row in rows)
    batch = special(rows, requests)
    for result in (batch, tuple(map(compute, rows)),
                   tuple(compute(IndexOnly(row)) for row in rows)):
        assert type(result) is tuple and len(result) == len(expected)
        for card, wanted in zip(result, expected):
            assert type(card) is tuple and len(card) == 3
            assert all(type(x) is int for x in card)
            assert card == wanted, (card, wanted)
    return batch, expected


def edge_rows():
    # Reprice the same SKU repeatedly across branch and rounding boundaries.
    for base in (1, 2, 5, 99, 100, 101, 2499, (1 << 30) - 1):
        for rate in (0, 1, 1250, 3333, 5000, 8750, 9999, 10000):
            for fixed in (0, base // 2, base):
                for floor in (1, max(1, base - 1), base):
                    yield (3, 1, 12, 6, 6, base, fixed, rate, floor)
    for active in (0, 1):
        for stock in (6, 11, 12, 13):
            yield (3, active, stock, 6, 6, 101, 0, 5000, 1)


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            actual, expected = validate(rows, requests)
            saved.append((actual, expected))
            assert len(rows) == 512 and len({r[0] for r in rows}) == 256
            assert len({r[0] for r in rows if r[1]}) == (16 if name == "ordinary" else 224)
            assert {a[0] for a in actual} == {0, 1, 2}
            assert any(a[2] > 0 for a in actual)
            validate(rows[::-1], requests)
    assert all(cases(1)[name] != cases(2)[name] for name in ("ordinary", "adverse"))
    actual, _ = validate(tuple(edge_rows()), ())
    assert actual[-4:] == ((1, 101, 0), (1, 101, 0), (2, 50, 101), (2, 50, 101))
    assert all(actual == expected for actual, expected in saved)
    print("Both seeds, both traffic patterns, reversed streams and boundary rows passed")


if __name__ == "__main__":
    main()
