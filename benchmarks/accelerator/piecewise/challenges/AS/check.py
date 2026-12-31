"""Prove each long prefix is affine and enumerate only the last 24 positions."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(expr, relations):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 0, 1, 1
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert type(op) is str and op in REL
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert a == 0 and b != 0
        relations.add(op)
    else:
        op, left, right = expr
        assert op in OPS
    dl, nl, hl = shape(left, relations)
    dr, nr, hr = shape(right, relations)
    return (dl + dr if expr[0] == "*" else max(dl, dr),
            nl + nr + 1, max(hl, hr) + 1)


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        return literal(yes if REL[op](a*x*x + b*x + c, 0) else no, x)
    op, left, right = expr
    return OPS[op](literal(left, x), literal(right, x))


def affine_degree(expr, end):
    if type(expr) is int:
        return 0
    if expr == "x":
        return 1
    if expr[0] == "if":
        _, op, _, b, c, yes, no = expr
        # A linear guard strictly on the same side of zero at both ends
        # cannot cross or even touch zero inside this prefix.
        assert c * (b*(end-1) + c) > 0
        return affine_degree(yes if REL[op](c, 0) else no, end)
    op, left, right = expr
    dl, dr = affine_degree(left, end), affine_degree(right, end)
    return dl + dr if op == "*" else max(dl, dr)


def check_total(n, expr):
    cut = max(0, n-24)
    total = sum(literal(expr, i) for i in range(cut, n))
    if cut:
        assert affine_degree(expr, cut) <= 1
        total += cut * (literal(expr, 0) + literal(expr, cut-1)) // 2
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == 8
    assert sum(n >= 10**15 - 13 for _, n, _, _ in data) >= 3
    assert any(n <= 1 for _, n, _, _ in data)
    relations = set()
    sizes = []
    for label, n, expr, expected in data:
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 20
        assert type(n) is type(expected) is int and 0 <= n <= 10**15
        degree, nodes, depth = shape(expr, relations)
        assert degree <= 8 and nodes <= 95 and depth <= 24
        sizes.append(nodes)
        actual = check_total(n, expr)
        assert actual == expected, (label, actual, expected)
    assert max(sizes) == 95 and relations == set(REL)
    print("Eight totals verified, including all six relations and one 95-node tree.")


if __name__ == "__main__":
    main()
