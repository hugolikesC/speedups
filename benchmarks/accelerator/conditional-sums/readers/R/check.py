"""Derive expected tuple trees from Python syntax data, without evaluation."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARE = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
           ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}


def decode(node, params):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 10**6
        return node.value
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -decode(node.operand, params)
    if isinstance(node, ast.BinOp):
        return BINARY[type(node.op)], decode(node.left, params), decode(node.right, params)
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    assert decode(test.comparators[0], params) == 0
    match decode(test.left, params):
        case ("+", ("+", ("*", ("*", a, "x"), "x"), ("*", b, "x")), c):
            op = COMPARE[type(test.ops[0])]
            return "if", op, a, b, c, decode(node.body, params), decode(node.orelse, params)
        case _:
            raise AssertionError("Malformed test fixture")


def shape(expr):
    if type(expr) is not tuple:
        assert type(expr) is int or (type(expr) is str and expr == "x")
        return 1, 1, int(expr == "x")
    if expr[0] == "if":
        assert all(type(coefficient) is int for coefficient in expr[2:5])
    left, right = shape(expr[-2]), shape(expr[-1])
    degree = left[2] + right[2] if expr[0] == "*" else max(left[2], right[2])
    return 1 + left[0] + right[0], 1 + max(left[1], right[1]), degree


def check(source, params):
    assert source.isascii() and len(source) <= 1024
    tree = ast.parse(source, mode="eval").body
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    assert names - {"sum", "x", "range"} == set(params) and len(params) <= 64
    body = tree.args[0].elt
    expected = params["n"], decode(body, params)
    original = params.copy()
    result = parse(source, params)
    assert params == original
    assert type(result) is tuple and type(result[0]) is int
    assert result == expected, (source, result, expected)
    nodes, depth, degree = shape(result[1])
    assert nodes <= 95 and depth <= 24 and degree <= 8
    return nodes, depth, degree


def combinations():
    ops = tuple(COMPARE.values())
    names = (("a", "b", "c"), ("ifRate", "x_2", "elseCharge"),
             ("A12", "tax3", "if_else"), ("x0", "forDay", "rangeFee"))
    sources = set()
    for i, op in enumerate(ops):
        for j in range(10):
            a, b, c = names[(i + j // 4) % len(names)]
            pad = " " * (j % 4)
            plus, times = pad + "+" + pad, pad + "*" + pad
            axx = times.join((a, "x", "x"))
            bx = times.join((b, "x"))
            lhs = plus.join((axx, bx, c))
            test = lhs + pad + op + pad + "0"
            test2 = f"{b}*x*x+{c}*x+{a}{ops[(i + 1) % 6]}0"
            yes = f"fee{plus}x{times}-7--9"
            no = f"x{times}(fee-x)- -1000000"
            gate = f"{yes} if {test} else {no}"
            bodies = (
                gate,
                f"({yes})if({test})else({no})",
                f"({gate})*x-x*fee+(-0)",
                f"x-({gate})-(-3)*(x+-2)",
                f"({gate}) if {test2} else -4",
                f"{gate} if {test2} else fee",
                f"({gate})*(1 if {test2} else x--1)",
                f"x*(({gate})+({gate}))-fee",
            )
            sign = -1 if j % 2 else 1
            params = {"n": (0, 1, 10**15)[j % 3], a: sign * 10**30,
                      b: -sign * (j + 1), c: -sign * 10**30, "fee": sign * 10**6}
            for k, body in enumerate(bodies):
                suffix = "for" if k == 1 else " for"
                source = f"sum{pad}({pad}{body}{suffix} x in range{pad}({pad}n{pad}){pad})"
                check(source, params)
                sources.add(source)
    assert len(sources) == 480


def boundaries():
    params = {"n": 10**15, "a": 17, "b": 0, "c": -3}
    test = "a*x*x+b*x+c!=0"
    body = f"x if {test} else -5"
    # The same text must bind afresh on the next call.
    source = f"sum({body} for x in range(n))"
    check(source, params)
    check(source, {"a": -17, "b": 12, "c": 0, "n": 0})
    check(
        "sum((x-- 15*x)if((((a)*x*x)+((b)*x)+(c))>=(0))else(- 3*-2)for x in range(n))",
        params,
    )
    check("sum(-1_000_000*x if a*x*x+b*x+c<0 else x-9_999 for x in range(n))", params)
    check(
        "sum(x_rate--3*elseCost if ifX*x*x+x1*x+elseX<=0 else "
        "-4 if x1*x*x+elseX*x+ifX==0 else 0 for x in range(n))",
        {"n": 7, "x_rate": -2, "elseCost": 8, "ifX": 0, "x1": -10**30, "elseX": 2},
    )
    check(source.replace("sum(", "sum(" + " " * (1024 - len(source))), params)
    check(f"sum({'(' * 120}{body}{')' * 120} for x in range(n))", params)
    power = "*".join(["x"] * 8)
    assert check(f"sum({power} if {test} else -1 for x in range(n))", params)[2] == 8
    deep = f"({body})" + "-x" * 22
    assert check(f"sum({deep} for x in range(n))", params)[1] == 24

    terms = ["x"] * 47
    while len(terms) > 1:
        terms = [f"({a}+{b})" for a, b in zip(terms[::2], terms[1::2])] + (
            terms[-1:] if len(terms) % 2 else []
        )
    assert check(f"sum({terms[0]} if {test} else 1 for x in range(n))", params)[0] == 95

    many = {"n": 128}
    body = "x"
    for i in range(14):
        many.update({f"a{i}": i + 1, f"b{i}": 2 - i, f"c{i}": -i, f"p{i}": i})
        body = f"p{i} if a{i}*x*x+b{i}*x+c{i}<0 else {body}"
    for i in range(14, 21):
        many[f"p{i}"] = -i
        body = f"p{i}+({body})"
    assert len(many) == 64
    check(f"sum({body} for x in range(n))", many)


if __name__ == "__main__":
    combinations()
    boundaries()
