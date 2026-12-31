"""Compare the freight specialist with the supplied literal calculation."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def compare(workload, data, known=None):
    original = data.copy()
    expected = workload.direct(data)
    result = solve(data)
    assert original == data
    assert type(result) is int and result == expected
    if known is not None:
        assert result == known
    # Independently reversing the tables preserves all matching rows.
    for key in data:
        assert solve({**data, key: data[key][::-1]}) == expected


def check_ties(workload):
    # Sixteen billed kilometres, ten daylight waves and six night waves.
    # The four loads cost 216, 60, 162 and 200 cents per billed kilometre.
    small = {
        "loads": ((0, 3500, 2, 1), (0, 3465, 1, 0), (0, 5250, 1, 2), (0, 12000, 1, 1)),
        "legs": ((0, 0, 4, 1), (0, 1, 2, 2), (0, 2, 3, 1), (0, 3, 5, 1)),
        "bands": ((0, 0, 6, 4), (0, 3500, 3, 2), (0, 12000, 5, 4), (0, 26000, 4, 1)),
        "days": ((0, 0, 2, 1), (0, 1, 2, 2), (0, 2, 3, 1), (0, 3, 3, 2)),
    }
    compare(workload, small, 10208)
    upper = {
        "loads": ((0, 44000, 3, 2),),
        "legs": ((0, 0, 55, 2),),
        "bands": ((0, 0, 5, 2),),
        "days": ((0, 0, 2, 1),),
    }
    compare(workload, upper, 3740)


def check_threshold_change(workload):
    # At full size, check only a marginal bill. No full direct join.
    data = workload.generate(859, 8192)
    route = data["loads"][0][0]
    distance = sum(km * crossings for key, _, km, crossings in data["legs"] if key == route)
    steps = {card: (day, night) for card, threshold, day, night in data["bands"]
             if threshold == 3500}
    increase = 0
    for card, _, day, night in data["days"]:
        if card in steps:
            a, b = steps[card]
            increase += distance * (2 * day * a + night * b)
    tail = data["loads"][1:]
    below = solve({**data, "loads": ((route, 3465, 2, 1),) + tail})
    at = solve({**data, "loads": ((route, 3500, 2, 1),) + tail})
    assert type(at) is type(below) is int
    assert at - below == increase > 0


def main(path):
    spec = importlib.util.spec_from_file_location("freight_application", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(180):
        compare(workload, workload.generate(seed, 1 + seed % 18))
    check_ties(workload)
    check_threshold_change(workload)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the workload file as the only argument.")
    main(sys.argv[1])
    print("Checks passed.")
