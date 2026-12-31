"""Compare the specialist with enumeration of matching physical row tuples."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 2, 3), (1, 1, 2), (0, 2, 1), (2, 1, 2))
MIN = -(1 << 31)
MAX = (1 << 31) - 1


def oracle(tables, edges, group):
    # Try rows in input table order, abandoning an unmatched prefix immediately.
    def choices(prefix):
        i = len(prefix)
        if i == len(tables):
            yield prefix
            return
        parent, a, b = edges[i - 1]
        for row in tables[i]:
            if row[b] == prefix[parent][a]:
                yield from choices(prefix + (row,))

    totals = {}
    seen = 0
    for root in tables[0]:
        key = root[group]
        for match in choices((root,)):
            seen += 1
            assert seen <= 25000
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + prod(row[0] for row in match)
    return tuple((k, *totals[k]) for k in sorted(totals))


def compare(tables, edges=EDGES, group=3, expected=None):
    assert edges == EDGES and group == 3
    answer = oracle(tables, edges, group)
    if expected is not None:
        assert answer == expected, (answer, expected)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
    assert result == answer, (tables, answer, result)
    return result


def fixed():
    # Every surviving entry has two lines, offers, servings and slots.
    tables = (
        ((-2, 7, MAX, MAX), (5, 0, MAX, MIN), (2, 7, MAX, MAX), (8, 0, 34, 5)),
        ((2, -13, 0, MAX), (7, -13, 0, 34), (-1, -13, 0, MAX), (9, 14, 0, MAX)),
        ((3, MIN, -13, 0), (7, 8, 15, 0), (-1, MIN, -13, 0), (5, 77, -13, 0)),
        ((4, MAX, 1, 0), (4, MAX, 1, 0)),
        ((5, 0, MIN, 0), (2, 0, 8, 0), (-2, 0, MIN, 1)),
    )
    compare(tables, expected=((MIN, 16, 240), (MAX, 32, 0)))
    cancelled = ((-3, 0, MIN, 0), (3, 1, MIN, 0))
    compare(tables[:4] + (cancelled,), expected=((MIN, 16, 0), (MAX, 32, 0)))
    compare(tables[:4] + (((1, 0, 0, 0),),), expected=())
    for i in range(5):
        compare(tables[:i] + ((),) + tables[i + 1:], expected=())
    same = ((MIN, 0, 0, 0),) * 2
    compare((same,) * 5, expected=((0, 32, 32 * MIN**5),))


def tiny(seed):
    rng = Random(seed)
    domain = rng.choice(((0,), (MIN, MAX), (-1, 0, 1), (-9987, -2, 8, 71, 90210)))
    weights = (MIN, -5, -1, 0, 1, 2, MAX)
    tables = []
    for index in range(5):
        rows = []
        for j in range(rng.randint(1, 4)):
            if j and rng.randrange(4) == 0:
                rows.append(rows[0])
                continue
            row = [rng.choice(weights), *(rng.choice(domain) for _ in range(3))]
            if index and not j and seed % 3:
                parent, a, b = EDGES[index - 1]
                row[b] = tables[parent][0][a]
            rows.append(tuple(row))
        tables.append(rows)
    if seed % 10 == 0:
        tables[(seed // 10) % 5] = []
    for table in tables:
        rng.shuffle(table)
    return tuple(tuple(table) for table in tables)


def application(path):
    spec = spec_from_file_location("menu_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (1, 5, 12, 41):
        for n in (1, 6, 12, 43, 85):
            tables, edges, group = workload.generate(seed, n)
            answer = compare(tables, edges, group)
            shuffled = []
            rng = Random(seed + n)
            for table in tables:
                shuffled.append(tuple(rng.sample(table, len(table))))
            assert solve(tuple(shuffled), edges, group) == answer


if __name__ == "__main__":
    fixed()
    for seed in range(240):
        compare(tiny(seed))
    application(sys.argv[1])
    print("Fixed, 240 random and 20 application cases passed, including permutations.")
