"""Differential checks for the next-day store offer policy."""

from workload import cases, compute, special


def marked_down(price, percent):
    # Half a cent of discount rounds down when the selling price rounds up.
    deduction, fraction = divmod(price * percent, 100)
    return price - deduction - int(fraction > 50)


def reference(row):
    day, item, price, cost, units, requests, normal, campaign, quote = row
    if units == 0:
        return (0, 0, 0)
    cover_days = (units + normal - 1) // normal
    if campaign:
        choices = [(marked_down(price, campaign), 2)]
    elif requests // normal >= 3 and cover_days <= 7:
        choices = [(price, 3)]
    else:
        choices = [(marked_down(price, 10), 4)] if cover_days > 14 else [(price, 1)]
        if quote > 0:
            choices.append((quote, 5))
    cents, reason = min(choices)
    minimum = cost + (cost + 9) // 10
    final = max(cents, minimum)
    return (final, price - final, 6 if final != cents else reason)


class IndexOnly:
    __hash__ = None

    def __init__(self, row):
        self.row = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 9
        return self.row[i]

    def __iter__(self):
        raise AssertionError("unexpected row iteration")

    def __eq__(self, other):
        raise AssertionError("unexpected row equality")


def verify(rows):
    expected = tuple(map(reference, rows))
    answers = special(rows, ())
    for batch in (answers, tuple(map(compute, rows)),
                  tuple(compute(IndexOnly(r)) for r in rows)):
        assert type(batch) is tuple and len(batch) == len(rows)
        for got, want in zip(batch, expected):
            assert type(got) is tuple and len(got) == 3
            assert all(type(x) is int for x in got)
            assert got == want, (got, want)
    return answers


def edge_cases():
    for price, cost in ((5, 4), (1005, 800), (2**30 - 1, 900000001)):
        floor = cost + (cost + 9) // 10
        for stock in (0, 1, 70, 71, 140, 141):
            for demand in (29, 30):
                for percent in (0, 10, 25):
                    for rival in (0, floor - 1, floor, marked_down(price, 10), price):
                        yield (1, 1, price, cost, stock, demand, 10, percent, rival)


def check():
    edges = tuple(edge_cases())
    saved = verify(edges)
    assert {row[2] for row in saved} == set(range(7))
    assert verify(edges[::-1]) == saved[::-1]
    assert compute((1, 1, 1005, 800, 141, 29, 10, 0, 905)) == (905, 100, 4)
    assert compute((1, 1, 1005, 800, 70, 30, 10, 0, 800)) == (1005, 0, 3)
    assert compute((1, 1, 1005, 800, 70, 30, 10, 20, 800)) == (880, 125, 6)

    generated = []
    for seed in (1, 2):
        batches = cases(seed)
        assert type(batches) is dict and tuple(batches) == ("ordinary", "adverse")
        generated.append(batches)
        for name, pair in batches.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and requests == ()
            assert type(rows) is tuple and len(rows) == 504
            for i, row in enumerate(rows):
                assert type(row) is tuple and len(row) == 9
                assert all(type(x) is int and 0 <= x < 2**30 for x in row)
                day, item, price, cost, stock, demand, usual, promo, rival = row
                assert (day, item) == (1 + i // 24, 1 + i % 24)
                assert usual > 0 and 0 < 11 * cost <= 10 * price and 0 <= promo <= 100
                if i >= 24:
                    prior = rows[i - 24][4]
                    assert stock in (max(0, prior - demand), max(0, prior + 7 * usual - demand))
            for day in range(21):
                today = rows[24 * day:24 * (day + 1)]
                spikes = sum(r[5] >= 3 * r[6] for r in today)
                assert spikes == (0 if day < 14 else 3 if name == "ordinary" else 12)
            verify(rows)
        assert batches["ordinary"][0][:336] == batches["adverse"][0][:336]
        assert cases(seed) == batches
    assert all(generated[0][name] != generated[1][name] for name in generated[0])
    assert saved == tuple(map(reference, edges))


if __name__ == "__main__":
    check()
    print("ok")
