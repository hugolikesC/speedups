"""Verify structure with syntax data and values with hand-derived formulas."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
RELATIONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
             ast.GtE: ">=", ast.Gt: ">"}
TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def parts(node, op):
    assert type(node) is ast.BinOp and type(node.op) is op
    return node.left, node.right


def predicate(test, params):
    assert type(test) is ast.Compare
    relation, = test.ops
    zero, = test.comparators
    assert type(zero) is ast.Constant and type(zero.value) is int and zero.value == 0
    terms, c = parts(test.left, ast.Add)
    square, linear = parts(terms, ast.Add)
    ax, x1 = parts(square, ast.Mult)
    a, x2 = parts(ax, ast.Mult)
    b, x3 = parts(linear, ast.Mult)
    assert all(type(v) is ast.Name and v.id == "x" for v in (x1, x2, x3))
    assert all(type(v) is ast.Name and v.id not in {"n", "x"} for v in (a, b, c))
    assert len({a.id, b.id, c.id}) == 3
    return RELATIONS[type(relation)], params[a.id], params[b.id], params[c.id]


def verify_node(node, expected, params, tests):
    if type(node) in (ast.Name, ast.Constant, ast.UnaryOp):
        if type(node) is ast.Name:
            assert node.id != "n"
            if node.id == "x":
                assert type(expected) is str and expected == "x"
                return 1, 1, 1
            value = params[node.id]
        else:
            sign = 1
            if type(node) is ast.UnaryOp:
                assert type(node.op) is ast.USub
                sign, node = -1, node.operand
            assert type(node) is ast.Constant and type(node.value) is int
            assert 0 <= node.value <= 1000000
            value = sign * node.value
        assert type(expected) is int and expected == value and abs(value) <= 1000000
        return 1, 1, 0

    assert type(expected) is tuple
    if type(node) is ast.IfExp:
        rule = predicate(node.test, params)
        tests.append(rule)
        assert len(expected) == 7 and expected[:5] == ("if",) + rule
        assert all(type(k) is int for k in expected[2:5])
        left, right = node.body, node.orelse
    else:
        assert type(node) is ast.BinOp
        assert len(expected) == 3 and expected[0] == BINARY[type(node.op)]
        left, right = node.left, node.right
    count, depth, degree = verify_node(left, expected[-2], params, tests)
    nc, nd, ng = verify_node(right, expected[-1], params, tests)
    power = degree+ng if expected[0] == "*" else max(degree, ng)
    return 1+count+nc, 1+max(depth, nd), power


def structure(source, params, output):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(")
    assert type(params) is dict and 1 <= len(params) <= 64
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key[0].isalpha() and key.isidentifier()
        assert not keyword.iskeyword(key) and not hasattr(builtins, key) and key != "x"
        assert type(value) is int and abs(value) <= 10**30
    assert type(output) is tuple and len(output) == 2 and type(output[0]) is int
    assert output[0] == params["n"] and 0 <= output[0] <= 10**15
    statement, = ast.parse(source).body
    call = statement.value
    assert type(call) is ast.Call and call.func.id == "sum" and not call.keywords
    expr, = call.args
    assert type(expr) is ast.GeneratorExp
    loop, = expr.generators
    assert not loop.is_async and not loop.ifs and loop.target.id == "x"
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(n)").body[0].value)
    names = {v.id for v in ast.walk(call) if type(v) is ast.Name}
    assert names - {"x", "sum", "range"} == set(params)
    for literal in ast.walk(call):
        if type(literal) is ast.Constant:
            assert ast.get_source_segment(source, literal) == str(literal.value)
    tests = []
    stats = verify_node(expr.elt, output[1], params, tests)
    assert stats[0] <= 95 and stats[1] <= 24 and stats[2] <= 8
    assert any(rule[1] != 0 for rule in tests)
    return stats, {rule[0] for rule in tests}


def at(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        chosen = yes if TEST[op]((a*x+b)*x+c, 0) else no
        return at(chosen, x)
    op, left, right = tree
    return ARITH[op](at(left, x), at(right, x))


def reference(label, x):
    if label == "closing":
        price = 1000000 if x in (10**15-1, 10**15) else x-4
        return -1000000 - (x+2)*price
    if label == "empty":
        return 0 if x in (0, 1) else -2000000
    if label == "factors":
        return (x+3 if 3 < x < 11 else x-3) * (x-2 if 6 <= x <= 12 else -2)
    if label == "nested":
        if x == 8:
            return -7
        return 2*x+6 if x < 5 else -4*x
    if label == "eighth":
        return (x**8 if x > 7 else 1) - x*x
    if label == "depth":
        return x-11 if x == 25 else -1-x
    if label == "capacity":
        return 4*x - (6 if 3 <= x <= 17 else 26)
    if label == "priority":
        return -24-2*x if x in (0, 1) else 3*x-1
    raise AssertionError(label)


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels, operators = set(), set()
    maxima = (0, 0, 0)
    for row in records:
        assert type(row) is tuple and len(row) == 4
        label, source, params, output = row
        assert type(label) is str and label.isascii() and label not in labels
        assert all(s.isalpha() and s.islower() for s in label.split("-"))
        labels.add(label)
        stats, signs = structure(source, params, output)
        maxima = tuple(max(a, b) for a, b in zip(maxima, stats))
        operators.update(signs)
        n, tree = output
        # These are expression probes. Positions outside the range are
        # intentional, including the excluded endpoint and the empty case.
        for x in set(range(33)) | {n//2, max(0, n-2), max(0, n-1), n, n+1}:
            assert at(tree, x) == reference(label, x), (label, x)
    assert maxima == (95, 24, 8) and operators == set(TEST)
    print("Eight trees and all point checks passed at the three structural limits")


if __name__ == "__main__":
    check()
