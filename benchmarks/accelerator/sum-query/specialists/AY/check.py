"""Compare independent tiny inputs with the original Python comprehension."""

import importlib.util
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve

LIMIT = 1_000_000


def compare(data, direct, expected=None):
    before = data.copy()
    reference = direct(data)
    if expected is not None:
        assert reference == expected
    answer = solve(data)
    assert type(answer) is int and answer == reference, (data, answer, reference)
    assert data == before and all(data[key] is before[key] for key in before)


def examples(direct):
    duties = ((-4, 7, -3, 2), (9, -2, 2, -5), (-4, 7, -3, 2),
              (8, 7, 1, 1), (9, 44, 6, 3))
    lockers = ((9, 5, 3, 1), (-4, 2, 1, -9), (-4, 99, 7, 8),
               (9, 5, 3, 1), (-4, 5, -2, 1), (9, 2, 6, -1))
    couriers = ((-2, 1, 1, -2), (7, -7, 8, 9))
    panels = ((5, 3, 6, 4), (2, 1, 4, 3))
    for riders in (couriers, couriers + ((7, 7, -8, -9),)):
        for controllers in (panels, panels + ((2, 0, -1, -1), panels[0])):
            data = dict(duties=duties, lockers=lockers, couriers=riders,
                        controllers=controllers)
            compare(data, direct)
    for name in data:
        compare({**data, name: ()}, direct, 0)
    compare({**data, "controllers": ((-99, 1, 2, 3),)}, direct, 0)
    compare({**data, "duties": ((9, -2, 5, 3), (9, -2, -5, 3))}, direct, 0)


def random_case(seed):
    rng = Random(seed)
    if seed % 3 == 0:
        keys = (-LIMIT, -2, -1, 0, LIMIT)
    elif seed % 3 == 1:
        keys = tuple(rng.randint(-LIMIT, LIMIT) for _ in range(7))
    else:
        keys = (0, 0, 0, 1)
    route, code, model = (rng.choice(keys) for _ in range(3))
    anchors = (("duties", (route, code)), ("lockers", (route, model)),
               ("couriers", (code,)), ("controllers", (model,)))
    data = {}
    for name, anchor in anchors:
        rows = []
        for j in range(rng.randint(1, 6)):
            if rows and rng.randrange(4) == 0:
                rows.append(rows[0])
                continue
            if seed % 5 == 0:
                row = [rng.choice(keys)] * 4
            else:
                row = [rng.randint(-LIMIT, LIMIT) for _ in range(4)]
            for k, value in enumerate(anchor):
                row[k] = value if j == 0 and seed % 4 else rng.choice(keys)
            rows.append(tuple(row))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 13 == 0:
        data[anchors[seed % 4][0]] = ()
    return data


def dense():
    # All four tables match completely. Only the closed form is evaluated.
    n = 2048
    m = LIMIT
    data = {
        "duties": ((-m, m, m, -m),) * n,
        "lockers": ((-m, 0, m, m),) * n,
        "couriers": ((m, m, -m, m),) * n,
        "controllers": ((0, -m, m, 0),) * n,
    }
    answer = solve(data)
    assert type(answer) is int and answer == n**4 * m * (m**2 - m)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("locker_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 2, 3, 11):
        for n in (1, 4, 9, 16, 32, 63):
            compare(workload.generate(seed, n), workload.direct)
    examples(workload.direct)
    for seed in range(360):
        compare(random_case(seed), workload.direct)
    dense()
