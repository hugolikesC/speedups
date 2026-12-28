"""Check storefront price lookup against independent chronological scans."""

from workload import cases, project, special


def _check(rows, wanted):
    prices = []
    for row in rows:
        at, regular, offer, begin, end, change = row
        expected = regular + change
        if at >= begin and at < end:
            expected += offer - regular
        actual = project(row)
        assert type(actual) is int and actual == expected
        prices.append(expected)
    answers = tuple(next((i for i, price in enumerate(prices) if price == query), -1)
                    for query in wanted)
    got = special(rows, wanted)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == answers
    return prices, got


def _edge_cases():
    # A correction produces the offer price just before the offer opens.
    rows = tuple((minute, 2599, 1999, 50, 100, change)
                 for minute, change in enumerate(
                     [0] * 49 + [-600, 25, -25] + [0] * 47 + [600] + [0] * 156))
    wanted = (2599, 1999, 2024, 1974, 0, -1, 10000, 1999, 2599, 1998, 2598, 2024)
    prices, reply = _check(rows, wanted)
    assert len(rows) == 256 and reply[:4] == (0, 49, 50, 51)
    assert prices[52] == 1999 and prices[99] == prices[100] == 2599
    flat = tuple((i, 3500, 3000, 0, 256, 0) for i in range(256))
    assert _check(flat, (3000, 3500) * 6)[1] == (0, -1) * 6
    closing = tuple((i, 3500, 3000, 0, 255, 0) for i in range(256))
    assert _check(closing, (3500, 3000) * 6)[1] == (255, 0) * 6
    assert special(rows, wanted) == reply


def main():
    _edge_cases()
    first = cases(1)
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == cases(seed)
        for name, pair in samples.items():
            rows, wanted = pair
            assert type(pair) is type(rows) is type(wanted) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(wanted) <= 96
            assert len(rows) * len(wanted) <= 120000
            assert all(type(q) is int for q in wanted) and len(set(wanted)) > 1
            for row in rows:
                assert type(row) is tuple and len(row) == 6
                assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
                assert 0 < row[2] < row[1] and row[3] < row[4]
            assert all(a[0] < b[0] for a, b in zip(rows, rows[1:]))
            assert any(row[5] for row in rows)
            prices, answer = _check(rows, wanted)
            assert len(set(prices)) < len(prices)
            assert -1 in answer and any(i >= 0 for i in answer)
            if seed == 2:
                assert rows != first[name][0] and wanted != first[name][1]
            print(seed, name, len(rows), len(wanted), len(set(prices)), answer.count(-1))
    print("Price lookups passed.")


if __name__ == "__main__":
    main()
