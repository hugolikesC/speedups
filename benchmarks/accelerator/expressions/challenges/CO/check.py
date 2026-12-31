"""Check the challenge inputs and independently evaluate their physical rows."""

from itertools import product
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "*": lambda left, right: True,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}

# For strict joins the two branches admit five and three paths, respectively.
# For inclusive joins the corresponding counts are 25 and 11. Mirroring
# duplicates the strict result and adds the original linear sum of -19 twice.
EXPECTED = {
    "strict": ((-3, 15, 6),),
    "inclusive": ((-3, 275, 352),),
    "mirror": ((8, 30, -26),),
    "equality": ((0, 15, 0), (1, 15, 2)),
    "exclusion": ((0, 30, 0), (1, 30, -4)),
    "free": ((0, 30, -30), (1, 30, 30)),
    "disjoint": (),
    # Each of three independent squared differences averages 2 * 10**12.
    "square": ((-9, 4096, 4096 * (2 * 10**12) ** 3),),
}


def integer(value, low=-1_000_000, high=1_000_000):
    assert type(value) is int and low <= value <= high, value


def shape(expr, n):
    """Count nodes, depth and terms before any algebraic simplification."""
    if type(expr) is int:
        integer(expr)
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        integer(left, 0, n - 1)
        integer(right, 0, 3)
        return 1, 1, 1
    assert op in ARITHMETIC
    ln, ld, lt = shape(left, n)
    rn, rd, rt = shape(right, n)
    return 1 + ln + rn, 1 + max(ld, rd), lt * rt if op == "*" else lt + rt


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label in EXPECTED
    assert label.isascii() and label.isalpha() and label.islower() and len(label) <= 16
    assert type(tables) is tuple and len(tables) == 8
    integer(group, 0, 3)
    for table in tables:
        assert type(table) is tuple and len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            for value in row:
                integer(value)
    choices = prod(max(1, len(table)) for table in tables)
    assert choices <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        integer(parent, 0, child - 1)
        integer(a, 0, 3)
        integer(b, 0, 3)
        assert type(op) is str and op in COMPARE
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if label == "square":
        assert (choices, terms) == (4096, 64)


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return ARITHMETIC[op](evaluate(left, rows), evaluate(right, rows))


def brute_force(label, tables, edges, group, expr):
    groups = {}
    left_roots, right_roots = set(), set()
    for rows in product(*tables):
        passes = [
            COMPARE[op](rows[parent][a], rows[child][b])
            for child, (parent, a, op, b) in enumerate(edges, 1)
        ]
        key = rows[0][group]
        if label == "disjoint":
            # Odd child indices belong to the left branch, even to the right.
            if all(passes[::2]):
                left_roots.add(key)
            if all(passes[1::2]):
                right_roots.add(key)
        if all(passes):
            count, total = groups.get(key, (0, 0))
            groups[key] = count + 1, total + evaluate(expr, rows)
    if label == "disjoint":
        assert left_roots == {0} and right_roots == {1}
    return tuple((k, *groups[k]) for k in sorted(groups))


def main():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    seen = set()
    operators = set()
    for case in inputs:
        validate(case)
        label = case[0]
        assert label not in seen
        seen.add(label)
        operators.update(edge[2] for edge in case[2])
        result = brute_force(*case)
        assert result == EXPECTED[label], (label, result, EXPECTED[label])
        for key, count, total in result:
            assert type(key) is type(count) is type(total) is int and count > 0
    assert seen == EXPECTED.keys() and operators == COMPARE.keys()
    assert inputs == tuple(cases())
    print("All eight cases passed contract checks and exact enumeration.")


if __name__ == "__main__":
    main()
