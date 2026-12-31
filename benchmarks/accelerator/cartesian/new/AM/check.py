"""Validate inputs and compare the formula with explicit stack assembly."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_tree(tree, references):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, x, y = tree
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(x) is int and x in (0, 1)
        assert type(y) is int and 0 <= y < 4
        references.add((x, y))
        return 1, 1, 1
    a, h, p = inspect_tree(x, references)
    b, j, q = inspect_tree(y, references)
    return 1 + a + b, 1 + max(h, j), p * q if op == "*" else p + q


def evaluate(tree, rows):
    if type(tree) is int:
        return tree
    op, x, y = tree
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def assemble(lot, setup):
    free, settled, sheet, loads = lot
    tiers, deck, cap, target = setup
    height = deck
    for level in range(tiers):
        if level:
            height += sheet
        height += free if level == tiers - 1 else settled
    height += cap
    return sum((height - target) ** 2 for _ in range(loads))


def validate(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2 and args == generate(seed, n)
    tables, tree = args
    assert type(tables) is tuple and len(tables) == 2
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 1 <= v <= 1_000_000 for v in row)
    assert all(1 <= free - settled <= 5 for free, settled, _, _ in tables[0])
    assert all(abs(goal - base - cap - 230 * tiers) <= 4
               for tiers, base, cap, goal in tables[1])
    refs = set()
    nodes, depth, terms = inspect_tree(tree, refs)
    assert nodes <= 127 and depth <= 32 and terms == 64
    assert refs == set(product(range(2), range(4)))
    return args


def check():
    for seed in (1, 8, 157):
        for n in (1, 3, 11, 19):
            tables, tree = validate(seed, n)
            for lot, setup in product(*tables):
                assert evaluate(tree, (lot, setup)) == assemble(lot, setup)

    tables, tree = validate(93, 8192)
    assert all(len(set(table)) > 1 for table in tables)
    lot = (230, 228, 2, 5)
    for goal, expected in ((1297, 45), (1300, 0), (1303, 45)):
        setup = (5, 144, 6, goal)
        assert evaluate(tree, (lot, setup)) == assemble(lot, setup) == expected
    print("Checks passed.")


if __name__ == "__main__":
    check()
