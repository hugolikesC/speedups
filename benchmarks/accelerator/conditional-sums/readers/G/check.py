"""Compare the reader with Python's syntax tree without running any sums."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


SIGNS = {
    ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
    ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">",
}
ARITHMETIC = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}


def convert(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return (ARITHMETIC[type(node.op)], convert(node.left, params),
                convert(node.right, params))
    assert isinstance(node, ast.IfExp)
    test = node.test
    quadratic = test.left.left.left
    linear = test.left.left.right
    constant = test.left.right
    return ("if", SIGNS[type(test.ops[0])], params[quadratic.left.left.id],
            params[linear.left.id], params[constant.id],
            convert(node.body, params), convert(node.orelse, params))


def shape(tree):
    if type(tree) is not tuple:
        return 1, 1, int(tree == "x")
    lsize, ldepth, ld = shape(tree[-2])
    rsize, rdepth, rd = shape(tree[-1])
    degree = ld + rd if tree[0] == "*" else max(ld, rd)
    return lsize + rsize + 1, max(ldepth, rdepth) + 1, degree


def exact(got, expected):
    assert type(got) is type(expected), (got, expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert got == expected, (got, expected)


def check(source, params):
    assert len(source.encode("ascii")) <= 1024
    assert len(params) <= 64
    generator = ast.parse(source).body[0].value.args[0]
    names = {n.id for n in ast.walk(generator) if isinstance(n, ast.Name)}
    assert names - {"x", "range"} == set(params)
    expr = convert(generator.elt, params)
    count, depth, degree = shape(expr)
    assert count <= 95 and depth <= 24 and degree <= 8
    before = params.copy()
    result = parse(source, params)
    assert params == before
    exact(result, (params["n"], expr))
    return count, depth, degree


def combinations():
    bound = 10**30
    checked = 0
    for op in SIGNS.values():
        for other in SIGNS.values():
            p = f"curve1*x*x+step_2*x+base3{op}0"
            label = "C_0else" if op == "==" else "C_0"
            q = f"A_9 * x  * x + B2*x + {label}  {other} 0"
            expressions = (
                f"x-3-rate*x if {p} else rate--4 if {q} else -1000000",
                f"(rate+2*x if {p} else -7)if {q} else(x- - 1)",
                f"(x*rate if {p} else 0)*(x if {q} else rate)-2",
                f"(rate if ({p})else(x if ({q})else -0))*-3*x",
                f"(((rate))) - (x-(3*x-1)) if {p} else 2*(x if {q} else 2)",
                f"0*(-6 if {p} else 2*x)+rate-(x*7 if {q} else x-x)",
            )
            for j, body in enumerate(expressions):
                if j % 2:
                    source = f"sum (  ({body})for  x in  range ( n ) )"
                else:
                    source = f"sum({body} for x in range(n))"
                for s in (-1, 0, 1):
                    params = {
                        "n": (0, 1, 10**15)[s + 1], "rate": s * 10**6,
                        "curve1": s * bound, "step_2": -s * bound,
                        "base3": -bound, "A_9": bound, "B2": 7 * s,
                        label: bound * s,
                    }
                    check(source, params)
                    checked += 1
    return checked


def limits():
    params = {"n": 10**15, "cost": 17, "fee": -6, "unit": 1}
    terms = ["unit"]
    for i in range(20):
        params.update({f"a{i}": i + 1, f"b{i}": -i, f"c{i}": 0})
        yes = "x*x*cost" if i == 0 else "x*cost" if i <= 5 else "cost"
        terms.append(f"({yes} if a{i}*x*x+b{i}*x+c{i}!=0 else fee)")
    source = "sum(" + "+".join(terms) + " for x in range(n))"
    source = source.replace("sum(", "sum(" + " " * (1024 - len(source)), 1)
    assert len(source) == 1024 and len(params) == 64
    assert check(source, params) == (95, 24, 2)

    params = {"n": 0, "a": -10**30, "b": 10**30, "c": -1}
    body = "x*x*x*x*x*x*x*x if a*x*x+b*x+c>=0 else -1000000"
    source = "sum(" + "(" * 150 + body + ")" * 150 + " for x in range(n))"
    assert check(source, params)[2] == 8

    # Reach maximum depth with either chain of alternative prices.
    yes = no = "0"
    for i in range(1, 24):
        yes = f"({yes})if a*x*x+b*x+c<0 else -{i}"
        no = f"-{i} if a*x*x+b*x+c>0 else {no}"
    for body in (yes, no):
        assert check(f"sum({body} for x in range(n))", params) == (47, 24, 0)
    return 4


if __name__ == "__main__":
    print(combinations() + limits(), "syntax trees matched")
