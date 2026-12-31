"""Compare the scanner with an independent translation of Python syntax data."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


ARITHMETIC = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
RELATIONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
             ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}


def coefficients(node):
    if isinstance(node, ast.Name):
        if node.id != "x":
            yield node.id
    else:
        assert isinstance(node, ast.BinOp)
        yield from coefficients(node.left)
        yield from coefficients(node.right)


def expected(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return (ARITHMETIC[type(node.op)], expected(node.left, params),
                expected(node.right, params))
    assert isinstance(node, ast.IfExp)
    op = RELATIONS[type(node.test.ops[0])]
    a, b, c = coefficients(node.test.left)
    return ("if", op, params[a], params[b], params[c],
            expected(node.body, params), expected(node.orelse, params))


def same_types(actual, wanted):
    assert type(actual) is type(wanted)
    if type(actual) is tuple:
        assert len(actual) == len(wanted)
        for a, b in zip(actual, wanted):
            same_types(a, b)
    else:
        assert actual == wanted


def compare(source, values):
    assert source.isascii() and len(source) <= 1024
    tree = ast.parse(source).body[0].value
    generator = tree.args[0]
    names = {p.id for p in ast.walk(generator) if isinstance(p, ast.Name)}
    params = {name: values[name] for name in sorted(names - {"x", "range"})}
    original = params.copy()
    expr = expected(generator.elt, params)
    stop = generator.generators[0].iter.args[0].id
    actual = parse(source, params)
    assert params == original
    assert actual == (values[stop], expr), source
    same_types(actual, (values[stop], expr))


def check():
    ops = ("<", "<=", "==", "!=", ">=", ">")
    patterns = (
        "x if {p} else -1",
        "-9*x*-3+4 if {p} else (x--2)*fee",
        "(x if {p} else fee)*(x+tax)-x*x",
        "(1 if {p} else 2) if {q} else (3 if {r} else 4)",
        "x if {p} else fee if {q} else -8*x if {r} else 0",
        "x-tax-fee+9*2*3 if {p} else x-(tax+fee)",
        "(-1 if {p} else -2)+(-3 if {q} else -4)*(x-5 if {r} else -6)",
        "0*(ifx if {p} else elsewhere)+x-x-(0-1)",
        "(x+1)*(x-1)*(x+2)*(x-2) if {p} else x*x*x*x*x*x*x*x",
        "(((-1000000))) if {p} else (((1000000)))",
        "((x*x if {p} else -4)*3 if {q} else -5)+for_1",
        "(fee-(x+tax)*(x- -7))*(2*x if {p} else (3 if {q} else x))",
    )
    limit = 10**30
    for style in range(9):
        sign = -1 if style % 2 else 1
        values = dict(n=(0, 1, 10**15)[style % 3],
                      A=sign * limit, b2=-sign * limit, cap=style - 4,
                      delta=0, E=-sign * 9, f=limit,
                      Q0=-limit, q_1=sign, q2=0,
                      fee=-1000000 * sign, tax=1000000 * sign,
                      ifx=0, elsewhere=-1, for_1=17)
        for j, op in enumerate(ops):
            p = "A*x*x+b2*x+cap" + op + "0"
            q = "delta*x*x + E*x + f " + ops[(j + 1) % 6] + " 0"
            r = "Q0 * x * x+q_1 * x+q2 " + ops[(j + 2) % 6] + "0"
            if style == 5:
                p = "(" + p + ")"
            if style == 6:
                p = "((A*x*x + b2*x) + (cap)) " + op + " (0)"
            if style == 7:
                p = "((A)*x*x + b2*(x) + cap " + op + " 0)"
            if style == 8:
                p = "(A*x*x+b2*x+cap)" + op + "0"
            for pattern in patterns:
                body = pattern.format(p=p, q=q, r=r)
                source = "sum(" + body + " for x in range(n))"
                if style == 1:
                    source = source.replace(" ", "   ")
                elif style == 2:
                    source = source.replace("(", " ( ").replace(")", " ) ")
                elif style == 3:
                    source = source.replace(" ", "\t")
                elif style == 4:
                    source = source.replace("*", " * ").replace("-", " - ")
                compare(source, values)

    compare("sum((fee)if(A*x*x+b2*x+cap<0)else(-2)for x in range(n))", values)
    grouped = "(" * 150 + "x" + ")" * 150
    compare("sum(" + grouped + " if A*x*x+b2*x+cap!=0 else tax for x in range(n))", values)
    leaves = ["x"] * 46 + ["(x if A*x*x+b2*x+cap==0 else -2)"]
    while len(leaves) > 1:
        leaves = ["(" + "+".join(leaves[i:i + 2]) + ")" for i in range(0, len(leaves), 2)]
    compare("sum(" + leaves[0] + " for x in range(n))", values)
    deep = "x" + "-1" * 22
    compare("sum(" + deep + " if A*x*x+b2*x+cap>=0 else -5 for x in range(n))", values)

    # Reach the parameter and byte limits together, without increasing
    # the degree or the depth beyond the grammar limits.
    many = {"n": 10**15}
    fields = []
    for j in range(16):
        a, b, c = f"a{j}", f"b{j}", f"c{j}"
        many[a], many[b], many[c] = limit - j, j, -limit + j
        if j == 15:
            name = "x"
        else:
            name = f"v{j}"
            many[name] = 3 - j
        fields.append(f"({name} if {a}*x*x+{b}*x+{c}!=0 else -2)")
    source = "sum(" + "+".join(fields) + " for x in range(n))"
    source = source[:4] + " " * (1024 - len(source)) + source[4:]
    assert len(many) == 64 and len(source) == 1024
    compare(source, many)


if __name__ == "__main__":
    check()
