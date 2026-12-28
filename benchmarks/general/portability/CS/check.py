"""Compare both quote implementations with an independent cost breakdown."""

import workload


def reference(row):
    booked = row[:7]
    (stock, guests, first, duration, daily, cap, delivery, km, per_van,
     fee, rate, setup, per_chair) = row[7:]
    free = min(stock - booked[d] for d in range(first, first + duration))
    shortage = max(guests - free, 0)
    rent = freight = labor = 0
    if not shortage:
        rent = min(guests * cap, sum(guests * daily for _ in range(duration)))
        if delivery:
            full, partial = divmod(guests, per_van)
            visit = 2 * km * rate
            freight = (full + bool(partial)) * (fee + visit + visit)
            if setup:
                labor = guests * per_chair
    return free, shortage, rent, freight, labor, sum((rent, freight, labor))


def validate_row(row):
    assert type(row) is tuple and len(row) == 20
    assert all(type(v) is int and 0 <= v < 2**30 for v in row)
    assert max(row[:7]) <= row[7] and row[8] > 0
    assert 0 <= row[9] < row[9] + row[10] <= 7
    assert row[13] in (0, 1) and row[18] in (0, 1)
    assert row[15] > 0


def verify(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        validate_row(row)
    expected = tuple(map(reference, rows))
    for results in (tuple(map(workload.compute, rows)), workload.special(rows, requests)):
        assert type(results) is tuple and results == expected
        for quote in results:
            assert type(quote) is tuple and len(quote) == 6
            assert all(type(field) is int for field in quote)
    return expected


def edges():
    # Touch every window, including sellouts, tied peaks and the last day.
    calendar = (0, 5, 5, 20, 60, 10, 0)
    rows = []
    for start in range(7):
        for days in range(1, 8 - start):
            for quantity in (1, 30, 31, 60, 61):
                for delivery in (0, 1):
                    for setup in (0, 1):
                        rows.append(calendar + (60, quantity, start, days, 150, 600,
                                                delivery, 0, 30, 800, 50, setup, 25))
    example = (20, 35, 50, 40, 0, 0, 0, 120, 60, 1, 3, 150, 600, 1, 10, 50, 2500, 50, 1, 75)
    assert workload.compute(example) == (70, 0, 27000, 9000, 4500, 40500)
    rows.extend((example, example[:8] + (71,) + example[9:], example))
    return tuple(rows)


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        samples = workload.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == workload.cases(seed)
        for name, sample in samples.items():
            assert type(sample) is tuple and len(sample) == 2
            if previous is not None:
                assert sample != previous[name]
            rows, requests = sample
            expected = verify(rows, requests)
            assert any(q[1] for q in expected)
            assert any(q[2] and not q[3] for q in expected)
            assert any(q[3] and not q[4] for q in expected)
            assert any(q[4] for q in expected)
            assert len(set(expected)) > 1
            saved.append((workload.special(rows, requests), expected))
            print(seed, name, len(rows), "previews checked")
        previous = samples
    boundary = edges()
    assert verify(boundary, ()) == verify(boundary[::-1], ())[::-1]
    assert all(old == expected for old, expected in saved)
    print(len(boundary), "edge previews checked in both orders")


if __name__ == "__main__":
    main()
