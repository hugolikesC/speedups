"""Structural checks and an independent offcut calculation for tiny runs."""

import operator
from itertools import product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"<=": operator.le, "==": operator.eq}


def integer(value, lower=-1_000_000, upper=1_000_000):
    return type(value) is int and lower <= value <= upper


def inspect(node, sources):
    if type(node) is int:
        assert integer(node)
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert integer(x, 0, 2) and integer(y, 0, 3)
        sources.add(x)
        return 1, 1, 1
    assert op in OPS
    ln, ld, lt = inspect(x, sources)
    rn, rd, rt = inspect(y, sources)
    terms = lt * rt if op == "*" else lt + rt
    return 1 + ln + rn, 1 + max(ld, rd), terms


def validate(data, n):
    assert type(data) is tuple and len(data) == 4
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 3
    for table, size in zip(tables, (n, (n + 3) // 4, (n + 7) // 8)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(integer, row))
    jobs, rolls, trials = tables
    assert all(q > 0 and area >= (w + 6) * (h + 6) for q, w, h, area in jobs)
    assert all(0 < limit <= web - 6 and weight > 0 for web, _, limit, weight in rolls)
    assert {row[1] for row in rolls} == {row[2] for row in trials}
    assert type(edges) is tuple and len(edges) == 2
    for i, edge in enumerate(edges, start=1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert integer(p, 0, i - 1) and integer(a, 0, 3) and integer(b, 0, 3)
        assert type(op) is str and op in TESTS
    assert edges == ((0, 1, "<=", 2), (1, 1, "==", 2))
    assert type(group) is int and group == 1
    sources = set()
    nodes, depth, terms = inspect(expr, sources)
    assert sources == {0, 1, 2}
    assert nodes <= 95 and depth <= 32 and terms == 7


def interpret(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return OPS[op](interpret(x, rows), interpret(y, rows))


def offcuts(job, roll, trial):
    copies, width, height, area = job
    web, surface, limit, weight = roll
    before, after, coating, spacing = trial
    if width > limit or surface != coating:
        return None
    # Compare discarded strips after subtracting the finished images.
    saved = 0
    discarded = (before + after) * web
    for copy in range(copies):
        saved += area - width * height
        discarded += height * (web - width)
        discarded += 2 * 3 * web
        if copy:
            discarded += spacing * web
    return width, weight * (saved - discarded)


def tiny(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    totals = {}
    for rows in product(*tables):
        reference = offcuts(*rows)
        accepted = all(TESTS[op](rows[p][a], rows[i][b])
                       for i, (p, a, op, b) in enumerate(edges, start=1))
        assert accepted == (reference is not None), rows
        if accepted:
            k, amount = rows[0][group], interpret(expr, rows)
            assert (k, amount) == reference and type(amount) is int
            count, total = totals.get(k, (0, 0))
            totals[k] = count + 1, total + amount
    return tuple((k, *totals[k]) for k in sorted(totals))


def boundaries(rules):
    # Equal feed and sheet areas on a single copy, regardless of gap width.
    small = ((1, 102, 152, 22_606),)
    narrow = ((127, 0, 102, 200),)
    tests = ((12, 8, 0, 1), (12, 8, 0, 4), (20, 12, 2, 3))
    assert tiny((small, narrow, tests), *rules) == ((102, 2, 0),)

    # The same web can fail by one millimetre or fit exactly.
    job = ((1, 203, 254, 216 * 279),)
    rolls = ((216, 0, 202, 200), (216, 0, 203, 200))
    assert tiny((job, rolls[:1], tests[:1]), *rules) == ()
    assert tiny((job, rolls, tests[:1]), *rules) == ((203, 1, -43_200),)

    # A four-copy run has three gaps. Physical duplicates must count twice.
    four = ((4, 102, 152, 22_606),)
    wide = ((152, 0, 139, 200),)
    trial = ((12, 8, 0, 2),)
    assert tiny((four, narrow, trial), *rules) == ((102, 1, 1_371_600),)
    assert tiny((four, wide, trial), *rules) == ((102, 1, -1_918_400),)
    assert tiny((four * 2, narrow + wide, trial), *rules) == ((102, 4, -1_093_600),)


def main():
    for invalid in (False, 0, 8193):
        try:
            generate(19, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    # A fixed replay record for use on each supported interpreter.
    assert generate(43, 3)[0] == (
        ((2, 102, 152, 22606), (16, 305, 457, 159390), (32, 127, 178, 30856)),
        ((432, 0, 419, 190),), ((23, 14, 0, 1),),
    )
    rules = generate(1, 1)[1:]
    boundaries(rules)
    for seed in (0, 5, 16, 43, 70, 285):
        for n in (1, 4, 5, 8, 9, 17, 25, 33, 45):
            data = generate(seed, n)
            validate(data, n)
            assert data[1:] == rules and data == generate(seed, n)
            tiny(*data)
    largest = generate(167, 8192)
    validate(largest, 8192)
    assert largest[1:] == rules and largest == generate(167, 8192)
    print("Checks passed.")


if __name__ == "__main__":
    main()
