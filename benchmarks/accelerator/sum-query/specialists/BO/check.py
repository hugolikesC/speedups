"""Compare the cabinet specialization with the supplied Python comprehension."""

from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("orders", "slides", "drawers", "fitters")
LIMIT = 1_000_000


def verify(data, expected):
    original = tuple(data.items())
    answer = solve(data)
    assert tuple(data.items()) == original
    assert type(answer) is int and answer == expected, (answer, expected)


def tiny(direct, data, known=None):
    assert prod(max(1, len(table)) for table in data.values()) <= 4096
    expected = direct(data)
    if known is not None:
        assert expected == known, (expected, known)
    verify(data, expected)


def boundaries(direct):
    # One slide clears the back, one ties the depth and one is too long.
    # The team meeting the requirement exactly qualifies.
    data = {
        "orders": ((2, 450, 3, 20000),),
        "slides": ((449, -7, 1000, 4), (450, -7, 1000, 4), (451, -7, 1000, 4)),
        "drawers": ((-7, 2000, 6, 2), (8, 2000, 6, 2)),
        "fitters": ((2, 50, 5, 1700), (1, 50, 5, 1700)),
    }
    tiny(direct, data, 16800)
    for name in NAMES:
        tiny(direct, {**data, name: ()}, 0)
        tiny(direct, {**data, name: data[name] * 2}, 33600)
    tiny(direct, {**data, "orders": ((2, 449, 3, 20000),)}, 0)
    tiny(direct, {**data, "drawers": data["drawers"][1:]}, 0)
    tiny(direct, {**data, "fitters": data["fitters"][1:]}, 0)
    tiny(direct, {**data, "orders": ((0, 450, 3, 20000),)}, -1700)

    # Zero sums of quantities or rates do not imply zero sums of products.
    correlated = {
        "orders": ((2, 0, 4, 5), (-2, 0, 1, -5)),
        "slides": ((-1, 0, 2, 0),),
        "drawers": ((0, 1, 0, 0),),
        "fitters": ((0, 3, 7, 0), (0, -3, -7, 0)),
    }
    tiny(direct, correlated, 4)
    correlated["orders"] = correlated["orders"][:1]
    tiny(direct, correlated, -112)

    # Different charges share a group. One system can span lengths and
    # skill requirements, while another uses an overlapping threshold.
    mixed = {
        "orders": ((2, 2, -3, -5), (4, 3, 1, 9), (0, 1, 6, 2)),
        "slides": ((1, 3, 20, 2), (1, 3, -11, 1), (2, 3, -4, 9), (1, 4, 8, 9)),
        "drawers": ((3, 8, 5, 1), (3, 7, 6, 1), (3, 5, -4, 2), (4, 2, 3, 2)),
        "fitters": ((1, 3, 5, 9), (2, -3, -1, 6), (2, 2, 3, -8)),
    }
    tiny(direct, mixed)
    tiny(direct, {k: rows[::-1] for k, rows in mixed.items()}, direct(mixed))

    # Equal and opposite job balances must cancel exactly.
    opposite = {**data, "orders": ((2, 450, 3, 20000), (2, 450, 3, 3200))}
    tiny(direct, opposite, 0)


def random_data(seed):
    rng = Random(seed)
    special = (-LIMIT, -3, -1, 0, 1, 2, 3, LIMIT)

    def value():
        return rng.choice(special) if rng.randrange(2) else rng.randint(-LIMIT, LIMIT)

    def row():
        return (value(),) * 4 if rng.randrange(6) == 0 else tuple(value() for _ in range(4))

    tables = [[row() for _ in range(rng.randint(1, 5))] for _ in NAMES]
    jobs, slides, boxes, teams = tables
    if seed % 4:
        # Guarantee at least one feasible combination on most trials.
        depth = rng.randint(-LIMIT + 1, LIMIT)
        code, grade = value(), value()
        jobs[0] = (value(), depth, value(), value())
        slides[0] = (depth - 1, code, value(), value())
        boxes[0] = (code, value(), value(), grade)
        teams[0] = (grade, value(), value(), value())
        if seed % 4 == 1:
            # One system can offer several lengths and several minimum grades.
            slides[1:] = [(length, code, price, time)
                          for length, _, price, time in slides[1:]]
            boxes[1:] = [(code, price, time, skill)
                         for _, price, time, skill in boxes[1:]]
        elif seed % 4 == 2:
            # The same raw thresholds recur while the other fields change.
            jobs[1:] = [(q, depth, k, b) for q, _, k, b in jobs[1:]]
            teams[1:] = [(grade, r, a, t) for _, r, a, t in teams[1:]]
    if seed % 3 == 0:
        for table in tables:
            table.append(table[0])
    if seed % 23 == 0:
        tables[(seed // 23) % 4].clear()
    for table in tables:
        rng.shuffle(table)
    return {name: tuple(table) for name, table in zip(NAMES, tables)}


def large():
    # Every combination qualifies. Price terms cancel while time and
    # alignment terms have different powers of the field bound.
    m = LIMIT
    n = 8192
    repeated = {
        "orders": ((m, m, m, m),) * n,
        "slides": ((-m, 0, m, m),) * n,
        "drawers": ((0, -m, m, m),) * n,
        "fitters": ((m, m, -m, m),) * n,
    }
    expected = n**4 * (m**2 - 2 * m**4 + m**3 - m)
    assert abs(expected) > 2**64
    verify(repeated, expected)

    # Every slide and box shares one system. The two independent thresholds
    # admit the strict and inclusive halves of a square, respectively.
    n = 512
    varied = {
        "orders": tuple((1, i, 2, 100) for i in range(n)),
        "slides": tuple((i, 4, 2, 1) for i in reversed(range(n))),
        "drawers": tuple((4, 3, 1, i) for i in range(n)),
        "fitters": tuple((i, 4, 2, 5) for i in reversed(range(n))),
    }
    strict = n * (n - 1) // 2
    inclusive = n * (n + 1) // 2
    verify(varied, 61 * strict * inclusive)


def main(path):
    spec = spec_from_file_location("cabinet_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    boundaries(workload.direct)
    for seed in (0, 11, 27, 501):
        for n in (1, 2, 4, 7, 11, 16):
            tiny(workload.direct, workload.generate(seed, n))
    for seed in range(400):
        try:
            tiny(workload.direct, random_data(seed))
        except AssertionError as error:
            raise AssertionError(seed) from error
    large()
    print("Passed 24 application inputs, 400 random inputs, boundaries and two large cases.")


if __name__ == "__main__":
    main(sys.argv[1])
