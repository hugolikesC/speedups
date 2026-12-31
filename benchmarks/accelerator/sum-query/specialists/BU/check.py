"""Compare arbitrary signed data with the original platform comprehension."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("changeovers", "manifests", "carriages", "releases")
M = 1_000_000


def compare(direct, data, known=None):
    assert prod(max(1, len(data[name])) for name in NAMES) <= 4096
    before = data.copy()
    expected = direct(data)
    if known is not None:
        assert expected == known
    result = solve(data)
    assert type(result) is int and result == expected, (data, result, expected)
    assert data == before


def small_cases(direct):
    data = {
        "changeovers": ((10, 1, 5, 1), (1, 1, 5, -1)),
        "manifests": ((0, 1, 1, 1),),
        "carriages": ((0, 0, 1, 0),),
        "releases": ((0, 0, 5, M), (1, 0, 9, 2)),
    }
    # The slope cancels, but each qualifying release still contributes nine.
    compare(direct, data, 18)
    for name in NAMES:
        compare(direct, {**data, name: ()}, 0)

    # The first delay ties the second threshold. Only the earlier turn applies.
    data["changeovers"] = ((2, 1, -1, 1), (7, 1, 5, 1))
    data["releases"] = ((0, 0, 5, -1), (0, 0, 6, 1), (0, 0, -1, M))
    compare(direct, data, 9)
    data["manifests"] *= 2
    data["carriages"] *= 3
    compare(direct, data, 54)
    data["manifests"] += ((0, 1, 1, -2),)
    compare(direct, data, 0)


def random_input(seed):
    rng = Random(seed)
    domain = (-M, -2, -1, 0, 1, 2, M)
    data = {}
    for name in NAMES:
        rows = []
        for _ in range(rng.randint(1, 5)):
            if seed % 4 == 0:
                rows.append([rng.randint(-M, M) for _ in range(4)])
            elif seed % 4 == 1:
                rows.append([rng.choice(domain)] * 4)
            else:
                rows.append([rng.choice(domain) for _ in range(4)])
        data[name] = rows

    turns, profiles, coaches, lags = (data[k] for k in NAMES)
    if seed % 5:
        profiles[0][1] = turns[0][1]
        coaches[0][0] = profiles[0][0]
        turns[0][2], lags[0][2] = sorted(rng.sample(domain, 2))
    if seed % 7 == 0:
        lags[0][2] = turns[0][2]
    if seed % 13 == 0:
        data[rng.choice(NAMES)] = []
    for name, rows in data.items():
        if len(rows) > 1 and rng.randrange(3) == 0:
            rows[-1] = rows[0][:]
        rng.shuffle(rows)
        data[name] = tuple(map(tuple, rows))
    return data


def large_cases():
    n = 8192
    dense = {
        "changeovers": ((M, -M, -M, M),) * n,
        "manifests": ((M, -M, 0, -M),) * n,
        "carriages": ((M, 0, M, M),) * n,
        "releases": ((0, 0, M, M),) * n,
    }
    answer = solve(dense)
    assert type(answer) is int and answer == -6 * M**5 * n**4

    # For all 0 <= i < j < n the contribution is exactly j - i.
    staircase = {
        "changeovers": tuple((0, -1, i, 1) for i in range(n)),
        "manifests": ((1, -1, 0, 1),),
        "carriages": ((1, 0, 0, 1),),
        "releases": tuple((0, 0, j, 1) for j in reversed(range(n))),
    }
    answer = solve(staircase)
    assert type(answer) is int and answer == n * (n - 1) * (n + 1) // 6


def main(path):
    spec = spec_from_file_location("platform_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (-8, 0, 1, 2, 311):
        for n in (1, 4, 8, 9, 12):
            compare(workload.direct, workload.generate(seed, n))
    small_cases(workload.direct)
    for trial in range(320):
        compare(workload.direct, random_input(trial))
    large_cases()


if __name__ == "__main__":
    main(sys.argv[1])
