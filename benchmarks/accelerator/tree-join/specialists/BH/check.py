"""Differential checks using the supplied application and small signed tables."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


EDGES = ((0, 1, 2), (0, 3, 2), (1, 3, 1), (2, 1, 3), (2, 3, 2))
LOW, HIGH = -(1 << 31), (1 << 31) - 1


def reference(tables, edges, group):
    assert prod(map(len, tables)) <= 10_000
    counts = {}
    scores = {}
    for rows in product(*tables):
        if all(rows[parent][a] == rows[i][b]
               for i, (parent, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            scores[label] = scores.get(label, 0) + prod(row[0] for row in rows)
    return tuple((label, counts[label], scores[label]) for label in sorted(counts))


def verify(tables, edges=EDGES, group=2):
    assert edges == EDGES and group == 2
    expected = reference(tables, edges, group)
    actual = solve(tables, edges, group)
    assert type(actual) is tuple and actual == expected, (actual, expected)
    for row in actual:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
    return actual


def application(path):
    spec = spec_from_file_location("freight_example", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    for seed in (1, 2, 11):
        for n in (1, 2, 5, 8):
            tables, edges, group = module.generate(seed, n)
            expected = verify(tables, edges, group)
            # Relabel every join column without changing which rows match.
            linked = {(i, b) for i, (_, _, b) in enumerate(edges, 1)}
            linked.update((parent, a) for parent, a, _ in edges)
            shifted = tuple(
                tuple(tuple(-37 * (x + 1) if (i, j) in linked else x
                            for j, x in enumerate(row)) for row in reversed(table))
                for i, table in enumerate(tables)
            )
            assert verify(shifted, edges, group) == expected


def boundaries():
    # Keys -1, 2 and 3 must stay distinct around a length-three array.
    tables = (
        ((1, 7, HIGH, 2), (2, 7, LOW, -1), (5, 7, 0, 3)),
        ((1, 0, 7, 5),),
        ((2, 2, 2, 0), (5, -1, -1, 0), (-2, 3, 3, 0)),
        ((1, 5, 0, 0),),
        ((1, 0, 0, 2), (-1, 1, 0, 2), (3, 0, 0, -1), (-2, 0, 0, 3)),
        ((1, 0, 0, 0),),
    )
    assert verify(tables) == ((LOW, 1, 30), (0, 1, 20), (HIGH, 2, 0))
    for i in range(6):
        assert verify(tables[:i] + ((),) + tables[i + 1:]) == ()
    copies = (((LOW, -1, -1, -1),) * 2,) * 6
    assert verify(copies) == ((-1, 64, 64 * LOW**6),)


def random_cases():
    domains = ((0,), (0, 1, 2), (-1, 0, 1, 2, 3), (LOW, -391, 4711, HIGH),
               (LOW, -1, 0, 1, HIGH))
    weights = (LOW, -7, -1, 0, 0, 1, 3, HIGH)
    for seed in range(250):
        rng = Random(seed)
        domain = domains[seed % len(domains)]
        tables = [
            [[rng.choice(weights), *(rng.choice(domain) for _ in range(3))]
             for _ in range(rng.randrange(1, 4))]
            for _ in range(6)
        ]
        if seed % 3:
            # Give arbitrary sparse inputs at least one full matching path.
            for child, (parent, a, b) in enumerate(EDGES, 1):
                tables[child][0][b] = tables[parent][0][a]
        for table in tables:
            if len(table) > 1 and rng.randrange(3) == 0:
                table[-1] = table[0][:]
            rng.shuffle(table)
        if seed % 17 == 0:
            tables[rng.randrange(6)] = []
        try:
            verify(tuple(tuple(map(tuple, table)) for table in tables))
        except AssertionError as exc:
            raise AssertionError(f"seed {seed}") from exc


if __name__ == "__main__":
    application(sys.argv[1])
    boundaries()
    random_cases()
    print("Application, sparse relabeling, boundaries and 250 random cases passed")
