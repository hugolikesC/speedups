"""Validate these zero-discriminant cases using short tables of differences."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_tree(tree, n, cuts, relations):
    """Return expanded node count, depth, degree and number of conditionals."""
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 1, 1, 0, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1, 0
    assert type(tree) is tuple and tree and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7
        _, relation, a, b, c, left, right = tree
        assert type(relation) is str and relation in ("<", "<=", "==", "!=", ">=", ">")
        relations.add(relation)
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert b * b == 4 * a * c
        # For nonconstant guards, 4*a*q(x) equals (2*a*x+b)**2.
        if a:
            root = -b // (2 * a)
            if 0 <= root < n and 2 * a * root + b == 0:
                cuts.update((root, root + 1))
    else:
        assert len(tree) == 3 and op in ("+", "-", "*")
        _, left, right = tree
    nl, dl, kl, il = inspect_tree(left, n, cuts, relations)
    nr, dr, kr, ir = inspect_tree(right, n, cuts, relations)
    degree = kl + kr if op == "*" else max(kl, kr)
    return 1 + nl + nr, 1 + max(dl, dr), degree, il + ir + (op == "if")


def cost(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    op = tree[0]
    if op == "if":
        _, relation, a, b, c, yes, no = tree
        q = (a * x + b) * x + c
        test = {"<": q < 0, "<=": q <= 0, "==": q == 0,
                "!=": q != 0, ">=": q >= 0, ">": q > 0}
        return cost(yes if test[relation] else no, x)
    left = cost(tree[1], x)
    right = cost(tree[2], x)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def subtotal(tree, lo, hi, degree):
    width = hi - lo
    values = [cost(tree, lo + i) for i in range(min(degree + 1, width))]
    if width <= degree + 1:
        return sum(values)
    # Summing binomial(x, k) over a run of width w gives binomial(w, k+1).
    result = 0
    for order in range(degree + 1):
        result += values[0] * comb(width, order + 1)
        values = [b - a for a, b in zip(values, values[1:])]
    return result


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels, relations = set(), set()
    near_limit = 0
    has_small = has_nested = has_adjacent = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, n, tree, expected = record
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert label not in labels and len(label) <= 12
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        cuts = {0, n}
        nodes, depth, degree, conditions = inspect_tree(tree, n, cuts, relations)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        near_limit += n >= 10**15 - 10
        has_small |= n <= 1
        has_nested |= conditions >= 3
        has_adjacent |= any({p + 1, p + 2, p + 3} <= cuts for p in cuts)
        points = sorted(cuts)
        actual = sum(subtotal(tree, a, b, degree) for a, b in zip(points, points[1:]))
        assert actual == expected, (label, actual, expected)
    assert near_limit >= 3 and has_small and has_nested and has_adjacent
    assert len(relations) == 6
    print("Eight totals verified with all six relations.")


if __name__ == "__main__":
    main()
