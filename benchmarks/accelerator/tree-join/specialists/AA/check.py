"""Small application fixtures and independent six-table enumerations."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 3, 2), (0, 2, 1), (2, 3, 3), (2, 3, 1), (1, 1, 3))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def check(tables, edges=EDGES, group=1):
    assert type(tables) is tuple and len(tables) == 6
    assert edges == EDGES and group == 1
    assert prod(max(1, len(table)) for table in tables) <= 4096
    hits = {}
    for rows in product(*tables):
        if all(rows[c][b] == rows[p][a] for c, (p, a, b) in enumerate(edges, 1)):
            hits.setdefault(rows[0][group], []).append(prod(row[0] for row in rows))
    expected = tuple((key, len(xs), sum(xs)) for key, xs in sorted(hits.items()))
    actual = solve(tables, edges, group)
    assert type(actual) is tuple
    for record in actual:
        assert type(record) is tuple and len(record) == 3
        assert all(type(x) is int for x in record)
    assert actual == expected, (tables, expected, actual)
    return actual


def application(path):
    spec = spec_from_file_location("survey_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 7, 23, 61):
        for n in (1, 3, 9):
            check(*app.generate(seed, n))


def examples():
    # Four orders give the first extra slot index 4. Key 4 must still
    # denote a different tile from key -1, even when -1 arrived first.
    tables = (
        ((2, LOW, 7, 0), (-1, 0, 7, -1), (3, HIGH, 7, 4), (4, 99, 7, 5)),
        ((-1, -9, -1, 0), (2, -9, 4, 1), (3, -9, 0, 1), (1, -9, -1, 1)),
        ((1, 7, 0, 2),),
        ((-2, 0, 0, 2),),
        ((1, 2, 0, 0),),
        ((2, 0, 0, -9),),
    )
    assert check(tables) == ((LOW, 1, -24), (0, 2, 0), (HIGH, 1, -24))
    assert check(tuple(table[::-1] for table in tables)) == check(tables)
    for i in range(6):
        assert check(tables[:i] + ((),) + tables[i + 1:]) == ()
    repeated = (((HIGH, LOW, LOW, LOW),) * 3,) * 6
    assert check(repeated) == ((LOW, 3**6, (3 * HIGH)**6),)


def random_cases():
    domains = (
        (0, 1, 2, 3, 4, 5),
        (LOW, -7, -1, 0, HIGH),
        (-8001, 9123, 505051),
        (0, 0, -1),
        (4,),
    )
    for seed in range(240):
        rng = Random(seed)
        keys = domains[seed % len(domains)]
        tables = []
        for table_id in range(6):
            rows = []
            for i in range(rng.randint(1, 4)):
                if i and rng.randrange(4) == 0:
                    rows.append(rows[0])
                    continue
                weight = rng.choice((LOW, -6, -1, 0, 1, 3, HIGH))
                row = [weight] + [rng.choice(keys) for _ in range(3)]
                # Plant a complete matching choice in half the trials.
                if table_id and not i and seed % 2:
                    p, a, b = EDGES[table_id - 1]
                    row[b] = tables[p][0][a]
                rows.append(tuple(row))
            tables.append(rows)
        for rows in tables:
            rng.shuffle(rows)
        if seed % 10 == 0:
            tables[(seed // 10) % 6] = []
        check(tuple(map(tuple, tables)))


if __name__ == "__main__":
    application(sys.argv[1])
    examples()
    random_cases()
    print("Application, edge cases and 240 independent random trials passed.")
