"""Small application cases and arbitrary rows on the same fixed schema."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 2), (1, 1, 2), (2, 3, 1), (0, 1, 3))
MIN, MAX = -(1 << 31), (1 << 31) - 1


def oracle(tables, edges, group):
    assert prod(map(len, tables)) <= 75_000
    contributions = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            contributions.setdefault(rows[0][group], []).append(prod(r[0] for r in rows))
    return tuple((h, len(ws), sum(ws)) for h, ws in sorted(contributions.items()))


def verify(tables, edges=EDGES, group=1):
    assert edges == EDGES and group == 1
    expected = oracle(tables, edges, group)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
    assert expected == result, (tables, expected, result)
    return result


def fixed():
    habitats = ((7, MAX, 0, 0), (2, MIN, 0, 0), (-2, MIN, 0, 0))
    tanks = ((1, 8, MIN, 0), (1, 9, MAX, 0))
    rounds = ((0, -1, 1, 0), (-4, -1, 2, 0))
    days = ((2, 0, 0, MIN), (1, 0, 0, MAX), (-2, 0, 0, MAX))
    good = ((2, 0, 8, -1), (3, 0, 9, -1), (-3, 0, 8, -1))
    bad = ((5, 0, 10, -1), (5, 0, 8, 1))
    # A first missing tank or species anywhere must not skip later movements.
    for position in range(4):
        for missing in (bad, bad[::-1]):
            moves = good[:position] + missing + good[position:]
            assert verify((habitats, tanks, moves, rounds, days)) == (
                (MIN, 8, 0), (MAX, 4, 84))
    assert verify((habitats, tanks, bad, rounds, days)) == ()
    # Repeated tank IDs can refer to several habitats and carry signed weights.
    shared = tanks + ((-5, 8, MAX, 0), (0, 8, MIN, 0), (1, 8, MIN, 0))
    verify((habitats, shared, good, rounds, days))
    # Violate each precondition separately.
    verify((habitats, tanks + ((1, 8, MAX, 1),), good, rounds, days))
    verify((habitats, (tanks[0], (-2, 9, MAX, 0)), good, rounds, days))
    verify((habitats, tanks, good, rounds, days[1:]))
    assert verify((((MIN, MIN, MIN, MIN),) * 3,) * 5) == (
        (MIN, 3 ** 5, (3 * MIN) ** 5),)
    for i in range(5):
        tables = [habitats, tanks, good, rounds, days]
        tables[i] = ()
        assert verify(tuple(tables)) == ()


def random_case(seed):
    rng = Random(seed)
    keys = rng.choice(((0,), (-1, 0, 1), (MIN, MAX, 0, 0),
                       (-1234567, -12, 36, 9991), (1, 2, 3, 4, 5)))
    tables = []
    for _ in range(5):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                w = rng.choice((MIN, -7, -1, 0, 1, 2, MAX))
                rows.append((w, rng.choice(keys), rng.choice(keys), rng.choice(keys)))
        tables.append(rows)

    habitats, tanks, moves, rounds, days = tables
    if seed % 3 == 0:
        # Exercise direct routing with shuffled, nonconsecutive signed tank IDs.
        h = habitats[0][1]
        days[0] = (days[0][0], 0, 0, h)
        ids = rng.sample((MIN, -7, 0, 13, MAX), len(tanks))
        tanks[:] = [(1, t, h, 0) for t in ids]
        for i, (w, visit, t, species) in enumerate(moves):
            if i == 0 or rng.randrange(2):
                moves[i] = (w, visit, rng.choice(ids), rng.choice(rounds)[1])
    if seed % 17 == 0:
        rng.choice(tables).clear()
    for rows in tables:
        rng.shuffle(rows)
    verify(tuple(map(tuple, tables)))


if __name__ == "__main__":
    spec = spec_from_file_location("aquarium", sys.argv[1])
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (1, 2):
        for n in (1, 4, 7, 13, 21, 33):
            verify(*app.generate(seed, n))
    fixed()
    for seed in range(384):
        random_case(seed)
    print("Passed 12 application examples, fixed checks and 384 randomized cases.")
