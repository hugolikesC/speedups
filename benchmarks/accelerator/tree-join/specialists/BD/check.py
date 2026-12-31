"""Check the fixed schema using independent enumeration of matching choices."""

import importlib.util
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve

EDGES = ((0, 1, 1), (1, 2, 1), (1, 3, 1), (3, 2, 1))
LOW, HIGH = -(2**31), 2**31 - 1


def reference(tables, edges, group):
    # Enumerate one choice at a time, stopping as soon as an edge fails.
    totals = {}
    chosen = []
    remaining = 250_000

    def extend(weight):
        nonlocal remaining
        child = len(chosen)
        if child == len(tables):
            label = chosen[0][group]
            n, s = totals.get(label, (0, 0))
            totals[label] = n + 1, s + weight
            return
        if child:
            parent, a, b = edges[child - 1]
            wanted = chosen[parent][a]
        for row in tables[child]:
            remaining -= 1
            assert remaining >= 0
            if child and row[b] != wanted:
                continue
            chosen.append(row)
            extend(weight * row[0])
            chosen.pop()

    extend(1)
    return tuple(sorted((key, count, total) for key, (count, total) in totals.items()))


def verify(tables, edges=EDGES, group=2, expected=None):
    assert edges == EDGES and group == 2
    if expected is None:
        expected = reference(tables, edges, group)
    result = solve(tables, edges, group)
    assert type(result) is tuple
    for item in result:
        assert type(item) is tuple and len(item) == 3
        assert all(type(field) is int for field in item)
    assert result == expected, (tables, result, expected)


def hand_checks():
    tables = (
        ((2, -1, LOW, 0), (-2, -1, LOW, 0), (1, -1, HIGH, 1),
         (-1, -2, 0, 0), (10, 7, 9, 2)),
        ((3, -1, 8, 11), (1, -1, 8, 11), (-4, -2, 9, 11)),
        ((1, 8, 0, 0), (-2, 8, 0, 0), (0, 9, 0, 0)),
        ((4, 11, 2, 3), (4, 11, 2, 3), (2, 11, 1, 3)),
        ((2, 2, 0, 0), (1, 2, 0, 0), (-1, 1, 0, 0)),
    )
    verify(tables, expected=((LOW, 40, 0), (0, 5, 0), (HIGH, 20, -88)))
    # Removing the second venue leaves two show rows with one surviving ID.
    one_show = tables[:2] + (tables[2][:2],) + tables[3:]
    verify(one_show, expected=((LOW, 40, 0), (HIGH, 20, -88)))
    for i in range(5):
        verify(tables[:i] + ((),) + tables[i + 1:], expected=())

    single = (((LOW, -9, -9, -9),),) * 5
    verify(single, expected=((-9, 1, LOW**5),))
    for i in range(1, 5):
        broken = single[:i] + (((LOW, 12, -9, -9),),) + single[i + 1:]
        verify(broken, expected=())

    block = ((LOW, 42, 42, 42),) * 256
    verify((block,) * 5, expected=((42, 256**5, (256 * LOW)**5),))


def random_tables(seed):
    rng = Random(seed)
    domain = rng.choice(((0,), (-2, -1), (-503, 0, 8291), (LOW, -2, -1, 0, HIGH)))
    weights = (LOW, -7, -1, 0, 1, 3, HIGH)
    anchor = [rng.choice(domain) for _ in range(4)]
    show, venue, tour, sku = anchor
    templates = ((show, rng.choice(domain), 91), (show, venue, tour),
                 (venue, 23, 0), (tour, sku, -8), (sku, 12, 7))
    empty = rng.randrange(5) if seed % 9 == 0 else -1
    tables = []
    for i, fields in enumerate(templates):
        rows = []
        if i != empty:
            if seed % 2 == 0:
                rows.append((rng.choice(weights), *fields))
            for _ in range(rng.randint(1, 4)):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append((rng.choice(weights), rng.choice(domain),
                                 rng.choice(domain), rng.choice(domain)))
            rng.shuffle(rows)
        tables.append(tuple(rows))
    return tuple(tables)


def check(path):
    spec = importlib.util.spec_from_file_location("application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    hand_checks()
    for seed in (0, 17, 109, 2059):
        for n in (1, 2, 7, 20, 49, 193):
            verify(*app.generate(seed, n))
    for seed in range(512):
        verify(random_tables(seed))


if __name__ == "__main__":
    check(sys.argv[1])
    print("Hand cases, 24 application inputs and 512 random trials passed")
