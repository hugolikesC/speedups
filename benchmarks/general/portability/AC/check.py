"""Reference calendar simulation and independent manifest checks."""

from itertools import product

from workload import cases, compute, special


def reference(row):
    day, ready, hub, service, zone, saturday, grams = row
    if service == 4:
        for trip in range(8 * 60, 18 * 60 + 1, 30):
            if trip >= ready:
                return day, trip, day, trip + 120
        return day + 1, 480, day + 1, 600

    departure = (14, 16, 18, 19)[service] * 60 + (-30, 0, 15, 45)[hub]
    outbound = (0, 2, 4) if service == 0 else (0, 1, 2, 3, 4)
    available = day * 1440 + ready + (30 if grams > 15000 else 0)
    while day % 7 not in outbound or day * 1440 + departure < available:
        day += 1

    if service == 0:
        remaining = 3 + zone + int(zone == 3)
    elif service == 1:
        remaining = zone + 1
    elif service == 2:
        remaining = 1 + zone // 2
    else:
        remaining = 1
    due = day
    while remaining:
        due += 1
        if due % 7 < 5 or (due % 7 == 5 and saturday and service in (2, 3)):
            remaining -= 1
    return day, departure, due, (20, 18, 12, 9)[service] * 60


class Indexed:
    """Expose individual integer reads only."""

    def __init__(self, values):
        self.values = values

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 7
        return self.values[i]

    def forbidden(self, *args):
        raise AssertionError("unsupported row access")

    __iter__ = __len__ = __hash__ = __eq__ = __bool__ = forbidden


def exact(answer, want):
    assert type(answer) is tuple and len(answer) == 4
    assert all(type(x) is int for x in answer)
    assert answer == want


def verify(rows):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    actual = special(rows, ())
    assert type(actual) is tuple and len(actual) == len(rows)
    for row, answer in zip(rows, actual):
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        day, minute, hub, tier, zone, sat, mass = row
        assert day >= 0 and 0 <= minute < 1440
        assert hub in range(4) and tier in range(5) and zone in range(4)
        assert sat in (0, 1) and 1 <= mass <= 30000
        assert tier != 4 or (zone == 0 and mass <= 5000)
        want = reference(row)
        exact(compute(row), want)
        exact(compute(Indexed(row)), want)
        exact(answer, want)


def boundaries():
    for day in range(7):
        batch = []
        for hub, tier, zone, sat, mass, delta in product(
                range(4), range(4), range(4), range(2), (15000, 15001), (-1, 0, 1)):
            cutoff = (840, 960, 1080, 1140)[tier] + (-30, 0, 15, 45)[hub]
            minute = cutoff - (30 if mass == 15001 else 0) + delta
            batch.append((day, minute, hub, tier, zone, sat, mass))
        verify(tuple(batch))
    minutes = (0, 479, 480, 481, 509, 510, 511, 1079, 1080, 1081, 1439)
    verify(tuple((day, t, 3, 4, 0, sat, 5000)
                 for day, t, sat in product(range(7), minutes, (0, 1))))
    # A late Friday shipment takes Monday's departure, even on a Saturday route.
    exact(compute((4, 1141, 1, 3, 2, 1, 1000)), (7, 1140, 8, 540))
    exact(compute((4, 1140, 1, 3, 2, 1, 1000)), (4, 1140, 5, 540))


def main():
    previous = None
    for seed in (1, 2):
        batches = cases(seed)
        assert type(batches) is dict and tuple(batches) == ("ordinary", "adverse")
        assert batches == cases(seed)
        for name, payload in batches.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert type(requests) is tuple and requests == ()
            verify(rows)
            assert {row[3] for row in rows} == set(range(5))
            if previous is not None:
                assert rows != previous[name][0]
        previous = batches
    boundaries()
    print("ok")


if __name__ == "__main__":
    main()
