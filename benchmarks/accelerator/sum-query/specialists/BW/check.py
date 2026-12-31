"""Compare the fixed solver with its original Python comprehension."""

import importlib.util
import sys
from random import Random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(direct, data):
    before = data.copy()
    expected = direct(data)
    answer = solve(data)
    assert type(answer) is int and answer == expected, (data, answer, expected)
    assert data == before
    return answer


def random_input(seed):
    rng = Random(seed)
    extremes = (-1000000, -19, -1, 0, 1, 23, 1000000)
    result = {}
    for name in ("scenes", "sessions", "coaches"):
        rows = []
        for _ in range(rng.randint(1, 7)):
            if rows and rng.randrange(4) == 0:
                row = rng.choice(rows)
            elif seed % 4 == 0:
                x = rng.choice(extremes)
                row = x, x, -x, x
            elif seed % 4 == 1:
                row = tuple(rng.randint(-1000000, 1000000) for _ in range(4))
            elif seed % 4 == 2:
                row = tuple(rng.randint(-2, 2) for _ in range(4))
            else:
                row = tuple(rng.choice(extremes) for _ in range(4))
            rows.append(row)
        rng.shuffle(rows)
        result[name] = tuple(rows)
    if seed % 17 == 0:
        result[("scenes", "sessions", "coaches")[(seed // 17) % 3]] = ()
    return result


def boundaries(direct):
    data = {
        "scenes": ((7, 60, 1000, 20000),),
        "sessions": ((3, 75, 60, 500), (4, -37, 59, 1)),
        "coaches": ((500, 7, 10, 100), (-5, 6, -10, 5)),
    }
    assert compare(direct, data) == 500
    data["scenes"] += ((7, 60, 1100, 19700),)
    assert compare(direct, data) == 0
    data["scenes"] += ((8, 60, 0, 500), (7, 61, 0, 500))
    assert compare(direct, data) == 0
    data["scenes"] += ((7, 60, 1000, 20000),)
    data["sessions"] *= 2
    data["coaches"] *= 3
    assert compare(direct, data) == 3000
    for name in data:
        assert compare(direct, {**data, name: ()}) == 0


def dense_extremes():
    m = 1000000
    copies = 4096
    data = {
        "scenes": ((m, -m, -m, m), (-m, m, m, -m)) * copies,
        "sessions": ((0, m, -m, m), (1, m, m, -m)) * copies,
        "coaches": ((m, -m, m, -m), (-m, m, -m, m)) * copies,
    }
    # In one copy, scene one accepts two rooms and one coach. Its two
    # rentals cancel, leaving 6*m**2 + 4*m. Scene two accepts only the
    # longer room and both coaches. Only the coach balance of 2*m**2 survives.
    expected = (8 * m**2 + 4 * m) * copies**3
    assert expected > 2**64
    answer = solve(data)
    assert type(answer) is int and answer == expected


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 2, 41, 137):
        for size in (1, 2, 3, 5, 8, 16, 23):
            compare(workload.direct, workload.generate(seed, size))
    boundaries(workload.direct)
    for seed in range(480):
        compare(workload.direct, random_input(seed))
    dense_extremes()
    boundaries(workload.direct)
    print("Passed 35 application cases, 480 random cases, boundaries and the dense identity.")


if __name__ == "__main__":
    main()
