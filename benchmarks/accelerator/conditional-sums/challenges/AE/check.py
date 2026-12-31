"""Read syntax as data and compare the supplied trees with pricing rules."""

import ast
import builtins
import operator
from os.path import abspath, dirname
import re
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def inspect_source(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and not re.search(r"[+*<>=!-] | [+*<>=!]", source)
    assert all(s == "0" or not s.startswith("0") for s in re.findall("[0-9]+", source))
    assert type(params) is dict and len(params) <= 64
    for key, value in params.items():
        assert type(key) is str and key.isascii() and len(key) == 1 and key.isalpha()
        assert key != "x" and not hasattr(builtins, key) and type(value) is int
    assert 0 <= params["n"] <= 10**15
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    body, = call.args
    assert isinstance(body, ast.GeneratorExp)
    loop, = body.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert stop.id == "n"

    used = {"n"}
    leading = []
    comparisons = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=",
                   ast.Gt: ">", ast.GtE: ">="}
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def predicate(test):
        assert isinstance(test, ast.Compare)
        relation, = test.ops
        zero, = test.comparators
        assert isinstance(zero, ast.Constant) and zero.value == 0
        poly = test.left
        assert isinstance(poly.op, ast.Add) and isinstance(poly.left.op, ast.Add)
        second = poly.left.left
        first = poly.left.right
        for term in (second, second.left, first):
            assert isinstance(term.op, ast.Mult) and term.right.id == "x"
        keys = (second.left.left.id, first.left.id, poly.right.id)
        assert len(set(keys)) == 3 and not set(keys).intersection(("n", "x"))
        used.update(keys)
        values = tuple(params[name] for name in keys)
        assert all(abs(coef) <= 10**30 for coef in values)
        leading.append(values[0])
        return "if", comparisons[type(relation)], *values

    def read(node):
        if isinstance(node, ast.Name):
            if node.id == "x":
                return "x", 1, 1, 1
            assert node.id != "n"
            used.add(node.id)
            assert abs(params[node.id]) <= 1000000
            return params[node.id], 1, 1, 0
        if isinstance(node, (ast.UnaryOp, ast.Constant)):
            sign = 1
            if isinstance(node, ast.UnaryOp):
                assert isinstance(node.op, ast.USub)
                node = node.operand
                sign = -1
            assert isinstance(node, ast.Constant) and type(node.value) is int
            assert 0 <= node.value <= 1000000
            return sign * node.value, 1, 1, 0
        if isinstance(node, ast.IfExp):
            head = predicate(node.test)
            left, right = node.body, node.orelse
        else:
            assert isinstance(node, ast.BinOp)
            head = (arithmetic[type(node.op)],)
            left, right = node.left, node.right
        ltree, ln, lh, ld = read(left)
        rtree, rn, rh, rd = read(right)
        degree = ld + rd if head[0] == "*" else max(ld, rd)
        return head + (ltree, rtree), 1 + ln + rn, 1 + max(lh, rh), degree

    tree, count, depth, degree = read(body.elt)
    assert used == set(params) and any(leading)
    assert count <= 95 and depth <= 24 and degree <= 8
    return params["n"], tree


def value(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    assert type(tree) is tuple
    if tree[0] == "if":
        _, symbol, a, b, c, yes, no = tree
        test = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
                "<=": operator.le, ">": operator.gt, ">=": operator.ge}
        selected = yes if test[symbol]((a*x+b)*x+c, 0) else no
        return value(selected, x)
    op, left, right = tree
    operation = {"+": operator.add, "-": operator.sub, "*": operator.mul}
    return operation[op](value(left, x), value(right, x))


def by_rule(label, x):
    # Independent values from factored roots, exceptional slots and
    # simplified rates. Only nonnegative coordinates are probed.
    if label == "last-credit":
        return 1000000 * (x - 2) if x == 10**15 - 1 else -2000000
    if label == "idle-bays":
        return 10**12 if x < 2 else x + 3
    if label == "peak-rate":
        return (7 + 2*x if 3 < x < 8 else 4) * (3 if 4 <= x <= 10 else -2)
    if label == "tiered-docks":
        return {2: 10, 13: 33}.get(x, 9)
    if label == "grid-options":
        return 44 if x == 4 else (x**4 - 121)**2
    if label == "staged-rate":
        if 1 <= x <= 8:
            return (26 if 2 <= x <= 4 else 34) - x
        return 5 - 2*x
    if label == "window-rebate":
        if x in (0, 10**15):
            return 7 + 2*x
        return x - 1 if x < 10**15 else 10
    assert label == "reserve"
    return x + 70 if 9 <= x <= 11 else 26


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    for row in data:
        assert type(row) is tuple and len(row) == 4
        label, source, params, expected = row
        assert re.fullmatch("[a-z]+(?:-[a-z]+)*", label) and label not in labels
        labels.add(label)
        assert inspect_source(source, params) == expected, label
        n, tree = expected
        # Points outside the sum check the extension of the expression,
        # including the empty schedule and roots at the excluded endpoint.
        points = set(range(20)) | {max(0, n-2), max(0, n-1), n, n+1}
        for x in points:
            assert value(tree, x) == by_rule(label, x), (label, x)
    sizes = {p["n"] for _, _, p, _ in data}
    limits = {v for _, _, p, _ in data for v in p.values()}
    assert {0, 10**15} <= sizes and {-10**30, 10**30, -1000000, 1000000} <= limits
    print("Eight exact trees and independent point rules passed")


if __name__ == "__main__":
    check()
