"""Check the specialist against a bounded, independent five-way join."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 2), (1, 3, 1), (1, 3, 2), (0, 1, 3))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(max(1, len(t)) for t in tables) <= 20000
    groups = {}
    for rows in product(*tables):
        for child, (parent, left, right) in enumerate(edges, 1):
            if rows[child][right] != rows[parent][left]:
                break
        else:
            key = rows[0][group]
            count, total = groups.get(key, (0, 0))
            groups[key] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def verify(tables, edges=EDGES, group=3, expected=None):
    assert edges == EDGES and group == 3
    direct = oracle(tables, edges, group)
    if expected is not None:
        assert direct == expected, (direct, expected)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for item in result:
        assert type(item) is tuple and len(item) == 3
        assert all(type(x) is int for x in item)
    assert result == direct, (tables, result, direct)
    return result


def hand_cases():
    tables = (
        ((2, 5, 1, -9), (2, 5, 1, -9), (-2, 5, 1, 11), (0, -1, 1, 5)),
        ((-3, 1, 5, 8000), (-3, 1, 5, 8000), (1, 1, 5, 3)),
        ((5, 8000, 0, 1), (-2, 8000, 1, 2), (2, 3, 0, 0)),
        ((4, 2, 8000, 1),),
        ((-7, 0, 0, 5), (-7, 0, 0, 5)),
    )
    verify(tables, expected=((-9, 16, 4032), (11, 8, -2016)))
    for i in range(5):
        verify(tables[:i] + ((),) + tables[i + 1:], expected=())
    verify(tables[:3] + (((1, 1, -8000, 2),),) + tables[4:], expected=())
    cancelled = ((1, 1, 8000, 1), (-1, 1, 8000, 2))
    verify(tables[:3] + (cancelled,) + tables[4:], expected=((-9, 32, 0), (11, 16, 0)))
    extremes = (((LOW, HIGH, HIGH, HIGH),) * 2,) * 5
    verify(extremes, expected=((HIGH, 32, -(1 << 160)),))


def generated(path):
    spec = spec_from_file_location("paint_application", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    for seed in (0, 5, 41, 109, -237):
        for n in (1, 2, 4, 7, 10, 12):
            verify(*module.generate(seed, n))


def random_cases():
    populated = empty = 0
    orientations = set()
    for seed in range(360):
        rng = Random(seed)
        keys = rng.choice(((-11,), (-1, 0, 1), (LOW, 0, HIGH),
                           (-70001, -14, 2, 1077, 300000001)))
        weights = (LOW, -9, -1, 0, 1, 7, HIGH)
        tables = []
        for i in range(5):
            rows = []
            for _ in range(rng.randint(1, 4)):
                rows.append([rng.choice(weights)] + [rng.choice(keys) for _ in range(3)])
            if i and seed % 3:
                parent, a, b = EDGES[i - 1]
                rows[0][b] = tables[parent][0][a]
            if len(rows) >= 2 and rng.randrange(3) == 0:
                rows[-1] = rows[0].copy()
            tables.append(rows)
        if seed % 11 == 0:
            tables[(seed // 11) % 5] = []
        for rows in tables:
            rng.shuffle(rows)
        args = tuple(tuple(map(tuple, rows)) for rows in tables)
        if verify(args):
            populated += 1
            orientations.add(len(args[2]) < len(args[3]))
        else:
            empty += 1
    assert populated >= 120 and empty >= 30 and len(orientations) == 2


if __name__ == "__main__":
    hand_cases()
    generated(sys.argv[1])
    random_cases()
    print("Hand checks, 30 application cases and 360 randomized cases passed")
