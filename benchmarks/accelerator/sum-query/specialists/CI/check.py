"""Compare the fixed solver with the supplied dispatch comprehension."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_source(path):
    spec = spec_from_file_location("dispatch_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(source, data, expected=None):
    before = data.copy()
    direct = source.direct(data)
    if expected is not None:
        assert direct == expected
    actual = solve(data)
    assert type(actual) is int and actual == direct, (data, actual, direct)
    assert data == before
    return actual


def hand_checks(source):
    data = {
        "bookings": ((3, 22, 10, 10),),
        "departures": ((22, 5, 30, 0), (23, 10, 1, 0)),
        "stacks": ((5, 0, 0, 1), (1, 2, 3, 2), (8, 1, 0, 3)),
    }
    verify(source, data, 140)
    for field in data:
        verify(source, {**data, field: ()}, 0)
    verify(source, {**data, "departures": ((-22, 50, 0, 0),)}, 0)

    # Zero route receipts still leave freight, processing and holding costs.
    cancelled = {
        "bookings": ((7, -8, 1, 0), (7, -8, -1, 0)),
        "departures": ((-8, 0, 0, 1), (-8, 4, 1, 2), (-8, 4, 1, 2)),
        "stacks": ((0, 2, 3, 0), (0, 1, -2, 0), (4, 8, 8, 0)),
    }
    verify(source, cancelled, -312)
    verify(source, data, 140)


def arbitrary(source):
    choices = (-1_000_000, -23, -1, 0, 1, 70, 1_000_000)
    nonzero = 0
    for seed in range(360):
        rng = Random(seed)
        domain = choices if seed % 3 else (-1, 0, 1)
        data = {}
        for field in ("bookings", "departures", "stacks"):
            rows = []
            for _ in range(rng.randint(1, 7)):
                if rng.randrange(5) == 0:
                    row = (rng.choice(domain),) * 4
                elif rng.randrange(3) == 0:
                    row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
                else:
                    row = tuple(rng.choice(domain) for _ in range(4))
                rows.append(row)
            if seed % 4:
                if field == "bookings":
                    rows[0] = (rows[0][0], -1, *rows[0][2:])
                elif field == "departures":
                    rows[0] = (-1, 1, *rows[0][2:])
                else:
                    rows[0] = (-1, *rows[0][1:])
            if len(rows) >= 2 and rng.randrange(3) == 0:
                rows[-1] = rows[0]
            rng.shuffle(rows)
            data[field] = tuple(rows)
        if seed % 13 == 0:
            data[tuple(data)[(seed // 13) % 3]] = ()
        nonzero += bool(verify(source, data))
    assert nonzero >= 180


def dense():
    # Two equal-size cutoff classes and two release classes. Three of the
    # four pairings qualify, with delays of M, 2M and M minutes.
    n, m = 8192, 1_000_000
    data = {
        "bookings": ((14, 7, 2, 48),) * n,
        "departures": ((7, m, 0, 5), (7, 0, 0, 6)) * (n // 2),
        "stacks": ((0, 0, m, 7), (-m, 0, m, 8)) * (n // 2),
    }
    expected = -(n**3) * m**2
    assert abs(expected) > 2**64
    actual = solve(data)
    assert type(actual) is int and actual == expected


if __name__ == "__main__":
    workload = load_source(sys.argv[1])
    for seed in (0, 17, -3, 490, 99, 10001):
        for n in (1, 4, 13, 21, 32):
            verify(workload, workload.generate(seed, n))
    hand_checks(workload)
    arbitrary(workload)
    dense()
    print("30 application cases, 360 random cases, hand checks and dense case passed")
