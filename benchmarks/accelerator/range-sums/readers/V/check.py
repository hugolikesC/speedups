"""Independent syntax-tree oracle for the fixed range-sum grammar."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def number(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    assert isinstance(node, ast.BinOp)
    left, right = number(node.left, env), number(node.right, env)
    if isinstance(node.op, ast.Add):
        return left + right
    assert isinstance(node.op, ast.Mult)
    return left * right


def expression(node, names, params):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in params:
            return params[node.id]
        return ("var", names.index(node.id))
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return (symbol, expression(node.left, names, params), expression(node.right, names, params))


def reference(source, params):
    stmt, = ast.parse(source.strip()).body
    assert isinstance(stmt, ast.Expr) and stmt.value.func.id == "sum"
    generator, = stmt.value.args
    assert isinstance(generator, ast.GeneratorExp)
    assert 1 <= len(generator.generators) <= 5
    env = params.copy()
    names = []
    bounds = []
    for loop in generator.generators:
        assert loop.iter.func.id == "range" and not loop.ifs
        stop, = loop.iter.args
        # Independent reconstruction by values at the origin and unit vectors.
        offset = number(stop, env)
        slopes = tuple(number(stop, {**env, name: 1}) - offset for name in names)
        assert 0 <= offset <= 10**15 and all(0 <= k <= 8 for k in slopes)
        bounds.append((offset,) + slopes)
        name = loop.target.id
        assert name not in env
        names.append(name)
        env[name] = 0
    identifiers = {n.id for n in ast.walk(stmt) if isinstance(n, ast.Name)}
    assert identifiers == set(env) | {"sum", "range"}
    return tuple(bounds), expression(generator.elt, names, params)


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert actual == expected, (actual, expected)


def cases():
    yield "sum(0 for i in range(0))", {}
    yield " sum  ( -1000000   for I9  in  range  ( 1000000000000000 ) )  ", {}
    yield "sum( (-0) for inx in range(7+9+0) )", {}
    yield "sum( ((x)) for x in range(n) for xx in range(x))", {"n": 1}
    yield "sum( p for x in range(n) )", {"n": 0, "p": -11}
    yield "sum( -9 - -3 * -2 + 5 - 6 for row in range(8))", {}
    yield "sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"n": 10**12, "c": -3}
    yield "sum(F0 + F - f for F in range(8) for f in range(F) for F0 in range(F+f))", {}
    yield "sum( x - (y - z) for x in range(0) for y in range(0) for z in range(0))", {}
    yield "sum(0 * i - 0 + (0 - i) for i in range(8))", {}
    yield (
        "sum(i*j*k*r*s-scale*scale+scale for i in range(n+n+0) "
        "for j in range(3*i+i+4*i) for k in range(j+i+i+6*i+3*j) "
        "for r in range(1+j+k+i+4*k) for s in range(2*i+j+7*r+r+k))",
        {"n": 500_000_000_000_000, "scale": -1_000_000},
    )
    yield (
        "sum ( p - -1 - p1 * (p_1 + p) for p_1 in range (n + n + n) "
        "for p11 in range (1 * p_1 + n + p_1 + 6 * p_1) )",
        {"p": 0, "p1": -8, "n": 3},
    )
    yield (
        "sum(a*a*a*a*a*a*a*a*a for a in range(1))",
        {},
    )
    yield "sum(" + "q" + "-1" * 23 + " for q in range(1))", {}
    tree = "k"
    for _ in range(5):
        tree = f"({tree}+{tree})"
    yield f"sum({tree} for k in range(2))", {}
    long_name = "x" + "for_in_sum_range_" * 20
    yield f"sum({long_name} for {long_name} in range(12))".rjust(800), {}

    for names in (
        ("x", "x1", "x_1", "xx", "x11"),
        ("forIndex", "in_range", "rangefor", "sumIndex", "inside_sum"),
    ):
        a, b, c, d, _ = names
        stops = (
            "sum_limit+2+for_fee+5",
            f"2*{a}+2+{a}+for_fee+5*{a}",
            f"{b}+3*{a}+{b}+0+for_fee",
            f"{a}+8*{c}+1+for_fee",
            f"2*{d}+{c}+{b}+1+2*{a}+{d}",
        )
        for size in range(1, 6):
            z = names[size-1]
            formulas = (
                f"({a}--3)*({z}+margin)",
                f"-7-{a}-{z}-margin",
                f"{a}*0*({z}+-1)*margin",
                f"{a}-({z}-(margin-1000000))",
                f"((-1000000))+({a}+{z})*(margin--1)",
                f"-1*-2*({a}*{z}*{a})+margin",
                f"(((margin)))+(({a}-{z})*({a}+{z}))",
            )
            for gap in ("", "  "):
                sep = " " + gap
                suffix = "".join(
                    f"{sep}for{sep}{name}{sep}in{sep}range{gap}({stop})"
                    for name, stop in zip(names[:size], stops)
                )
                for formula in formulas:
                    source = f"{gap}sum{gap}({formula}{suffix}){gap}"
                    source = source.replace("(", "(" + gap).replace(")", gap + ")")
                    source = source.replace("*", gap + "*" + gap).replace("+", gap + "+" + gap)
                    for margin in (-1_000_000, 0, 41):
                        yield source, {"sum_limit": 10**15 - 12, "for_fee": 5, "margin": margin}


def check():
    count = 0
    for source, params in cases():
        assert source.isascii() and source.isprintable() and len(source) <= 800
        before = params.copy()
        expected = reference(source, params)
        actual = read(source, params)
        assert params == before
        compare(actual, expected)
        count += 1
    assert count == 436


if __name__ == "__main__":
    check()
