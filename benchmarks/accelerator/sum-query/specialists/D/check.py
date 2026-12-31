"""Compare the specialized frame quotation with the supplied comprehension."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(direct, data, expected=None):
    assert len(data["orders"]) * len(data["kits"]) * len(data["routes"]) <= 4096
    before = tuple(data.items())
    reference = direct(data)
    if expected is not None:
        assert reference == expected
    actual = solve(data)
    assert type(actual) is int and actual == reference, (data, reference, actual)
    assert tuple(data.items()) == before


def random_input(seed):
    rng = Random(seed)
    data = {}
    for name in ("orders", "kits", "routes"):
        rows = []
        for _ in range(rng.randint(1, 6)):
            if rows and rng.randrange(4) == 0:
                row = rng.choice(rows)
            elif seed % 3 == 0:
                row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
            else:
                row = tuple(rng.choice((-1_000_000, -7, -1, 0, 2, 1_000_000))
                            for _ in range(4))
            if rng.randrange(5) == 0:
                row = (row[0],) * 4
            rows.append(row)
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 13 == 0:
        data[rng.choice(("orders", "kits", "routes"))] = ()
    return data


def fixtures(direct):
    cancelled = {
        "orders": ((2, 3, 4, 2),),
        "kits": ((1, 1, 7, 0), (2, 3, -1, 1)),
        "routes": ((1, 2, 3, 2), (4, 5, -6, 1)),
    }
    compare(direct, cancelled, 90_000_000)
    # Total quantity and frequency vanish but the weighted volume does not.
    signed = {
        "orders": ((2, 3, 4, 1), (2, 3, 5, -1)),
        "kits": ((0, 0, 0, 0), (1, 0, 0, 0)),
        "routes": ((0, 0, 4, 1), (0, 0, 1, -1)),
    }
    compare(direct, signed, -78)
    for name in signed:
        compare(direct, {**signed, name: ()}, 0)

    # Two parcels of 0.03 cubic metres cost 2,350 cents including pickup.
    one = {
        "orders": ((40, 50, 4, 2),),
        "kits": ((5, 3, 100, 150),),
        "routes": ((500, 75, 20_000, 3),),
    }
    compare(direct, one, 7_050_000_000)
    large = {name: rows * 8192 for name, rows in one.items()}
    actual = solve(large)
    assert type(actual) is int and actual == 7_050_000_000 * 8192**3


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("frame_orders", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(6):
        for n in (1, 4, 8, 9, 16, 29, 48):
            compare(workload.direct, workload.generate(seed, n))
    for seed in range(360):
        compare(workload.direct, random_input(seed))
    fixtures(workload.direct)
    print("Passed 42 application cases, 360 independent cases and closed-form checks")
