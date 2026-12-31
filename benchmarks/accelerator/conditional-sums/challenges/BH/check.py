"""Validate the static source as syntax data and compare independent point formulas."""

import ast
import builtins
import keyword
import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
SIGNS = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
           "==": operator.eq, "!=": operator.ne}


def split(node, operation):
    assert isinstance(node, ast.BinOp) and isinstance(node.op, operation)
    return node.left, node.right


def decode(source, params):
    assert type(source) is str and len(source.encode("ascii")) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and 1 <= len(params) <= 64
    assert all(type(name) is str and type(value) is int for name, value in params.items())
    assert 0 <= params["n"] <= 10**15
    for name in params.keys() - {"n"}:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name) and name != "x"

    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    expression, = call.args
    assert isinstance(expression, ast.GeneratorExp)
    loop, = expression.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert stop.id == "n"
    used = {"n"}
    leading = []

    def param(node, cap):
        assert isinstance(node, ast.Name) and node.id not in ("x", "n")
        used.add(node.id)
        value = params[node.id]
        assert abs(value) <= cap
        return value

    def number(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 1_000_000
        assert ast.get_source_segment(source, node) == str(node.value)
        return node.value

    def visit(node):
        if isinstance(node, ast.Constant):
            return number(node)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -number(node.operand)
        if isinstance(node, ast.Name):
            return "x" if node.id == "x" else param(node, 1_000_000)
        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)], visit(node.left), visit(node.right)

        assert isinstance(node, ast.IfExp) and isinstance(node.test, ast.Compare)
        comparison, = node.test.ops
        right, = node.test.comparators
        assert number(right) == 0
        terms, c = split(node.test.left, ast.Add)
        square, linear = split(terms, ast.Add)
        partial, u = split(square, ast.Mult)
        a, v = split(partial, ast.Mult)
        b, w = split(linear, ast.Mult)
        assert u.id == v.id == w.id == "x"
        assert len({a.id, b.id, c.id}) == 3
        coeff = tuple(param(value, 10**30) for value in (a, b, c))
        leading.append(coeff[0])
        return ("if", SIGNS[type(comparison)], *coeff, visit(node.body), visit(node.orelse))

    tree = visit(expression.elt)
    assert any(leading) and used == params.keys()
    return params["n"], tree


def shape(tree):
    if type(tree) is int:
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in COMPARE
        assert all(type(value) is int for value in tree[2:5])
    else:
        assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    lc, lh, ld = shape(tree[-2])
    rc, rh, rd = shape(tree[-1])
    degree = ld + rd if tree[0] == "*" else max(ld, rd)
    return lc + rc + 1, max(lh, rh) + 1, degree


def at(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return at(yes if COMPARE[op]((a*x + b)*x + c, 0) else no, x)
    left, right = at(tree[1], x), at(tree[2], x)
    if tree[0] == "+":
        return left + right
    if tree[0] == "-":
        return left - right
    return left * right


def manual(label, x):
    # Direct integer cutoffs for nonnegative x, independent of the tree.
    if label == "zero-stop":
        return (x + 1) * 1_000_000 if x <= 1 else -1_000_000
    if label == "late-rate":
        return 2*x - 7 if x == 999_999_999_999_998 else 17 - x
    if label == "token-edges":
        return (-5 if 3 <= x <= 7 else 17) * (x - 2) - 9
    if label == "mixed-case":
        if 2 <= x <= 10:
            return 6*x
        return -4 if x in (11, 17) else 5 - x
    if label == "two-stages":
        return (10 if x >= 3 else -8) * (2 if x >= 4 else -1)
    if label == "degree-eight":
        factor = -2 if x in (5, 6) else (x + 2) * x**3
        return x**2 * (x**2 - 9) * factor
    if label == "shared-tariff":
        if x == 4 or x == 10:
            return 11 * (x + 1)
        return -4 if 4 < x < 10 else 6
    assert label == "full-schedule"
    return (15, 15, -21, 75, 141, 201, 950)[min(x, 6)]


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert examples == cases()
    names = set()
    samples = 0
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, expected = example
        assert type(label) is str and label.isascii() and label not in names
        assert all(word.isalpha() and word.islower() for word in label.split("-"))
        names.add(label)
        assert type(expected) is tuple and type(expected[0]) is int
        assert decode(source, params) == expected, label
        n, tree = expected
        count, depth, degree = shape(tree)
        assert count <= 95 and depth <= 24 and degree <= 8
        if label == "full-schedule":
            assert (len(params), count, depth) == (64, 95, 24)
        if label == "degree-eight":
            assert degree == 8
        if n == 0:
            # Check the retained body separately, without adding any terms.
            probes = (0, 1, 2)
        elif n < 100:
            probes = range(n)
        else:
            probes = (*range(20), n // 2, n - 3, n - 2, n - 1)
        for x in probes:
            assert at(tree, x) == manual(label, x), (label, x)
            samples += 1
    print("Verified", len(examples), "source trees and", samples, "point values")


if __name__ == "__main__":
    main()
