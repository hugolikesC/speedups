"""Differential tests using Python syntax trees as nonexecuting data."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


ARITHMETIC = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARISONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
               ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}


def oracle(node, params):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return (ARITHMETIC[type(node.op)], oracle(node.left, params),
                oracle(node.right, params))
    assert isinstance(node, ast.IfExp)
    test = node.test
    names = sorted((v.col_offset, v.id) for v in ast.walk(test.left)
                   if isinstance(v, ast.Name) and v.id != "x")
    a, b, c = (params[name] for _, name in names)
    return ("if", COMPARISONS[type(test.ops[0])], a, b, c,
            oracle(node.body, params), oracle(node.orelse, params))


def stats(node):
    if type(node) is not tuple:
        assert type(node) is int or (type(node) is str and node == "x")
        return 1, 1, int(node == "x")
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str
        assert all(type(k) is int for k in node[2:5])
    else:
        assert len(node) == 3
    assert type(node[0]) is str
    a, b, c = stats(node[-2])
    d, e, f = stats(node[-1])
    return a + d + 1, max(b, e) + 1, c + f if node[0] == "*" else max(c, f)


def check(source, seed):
    assert source.isascii() and len(source) <= 1024
    body = ast.parse(source, mode="eval").body.args[0].elt
    names = sorted({v.id for v in ast.walk(body)
                    if isinstance(v, ast.Name) and v.id != "x"})
    coeffs = {v.id for node in ast.walk(body) if isinstance(node, ast.Compare)
              for v in ast.walk(node) if isinstance(v, ast.Name) and v.id != "x"}
    n = (0, 1, 10**15, 319)[seed % 4]
    params = {"n": n}
    for i, name in enumerate(names):
        if name in coeffs:
            params[name] = (10**30, -10**30, 1, -19, 3)[(i + seed) % 5]
            if seed % 4 == 1 and name in ("xA", "xB", "xC", "b", "c"):
                params[name] = 0
        else:
            params[name] = (0, -1, 1, -10**6, 10**6)[(i + seed) % 5]
    assert len(params) <= 64
    before = params.copy()
    expected = n, oracle(body, params)
    got = parse(source, params)
    assert params == before
    assert type(got) is tuple and type(got[0]) is int
    assert got == expected, (source, got, expected)
    count, depth, degree = stats(got[1])
    assert count <= 95 and depth <= 24 and degree <= 8
    return count, depth, degree


def examples():
    rng = Random(71791)
    comparisons = tuple(COMPARISONS.values())
    leaves = ("x", "x0", "after_if", "elsewhere", "before", "fee_4",
              "-9", "- 12", "-0", "1000000", "(-1000000)", "0")
    for index in range(600):
        a, b, c = (rng.choice(leaves) for _ in range(3))
        p = f"cost*x*x+cost2*x+cost_more{comparisons[index % 6]}0"
        q = f"xA * x * x + xB * x + xC {rng.choice(comparisons)} 0"
        if index % 5 == 0:
            p = f"({p})"
        if index % 7 == 0:
            q = f"({q})"
        bodies = (
            f"{a} + {b} * x - x*-2 if {p} else {c}",
            f"{a} if {p} else {b} if {q} else {c}",
            f"({a} if {p} else {b}) if {q} else {c}",
            f"({a} if {p} else {b})*({b} if {q} else {c})*x",
            f"x--2--3-({a} if {p} else {b})-{c}",
            f"(({a}+x)*({b}-x) if {p} else -4*{c})+-5",
            f"({a} if {p} else {b}*x) - ({c} if {q} else x*-7)",
            f"({a} if {p} else ({b}+1 if {q} else 2))*({c}-x)",
            f"((x - {a} - {b})*{c} if {q} else x) if {p} else 0",
            f"x*({b} if {q} else 2)-{a} if {p} else {c}+x*x",
        )
        body = bodies[index % len(bodies)]
        if index % 3 == 0:
            body = "((" + body + "))"
        source = f"sum({body} for x in range(n))"
        spaces = ("", " ", "  ", "\t")
        for ch in "()*+-":
            source = source.replace(ch, rng.choice(spaces) + ch + rng.choice(spaces))
        check(source, index)


def boundaries():
    check("sum((x)if(a*x*x+b*x+c!=0)else-3 for x in range(n))", 10)
    check("sum(-5*-3 if ((a*x*x + b*x + c) >= (0)) else x--2 for x in range(n))", 11)
    assert check("sum(x*x*x*x*x*x*x*x if a*x*x+b*x+c<0 else -2 for x in range(n))", 12)[2] == 8
    # Exercise a full right-associated chain and the node limit separately.
    chain = "x if a*x*x+b*x+c==0 else " * 23 + "x"
    assert check(f"sum({chain} for x in range(n))", 13)[1] == 24
    pieces = ["(x if a*x*x+b*x+c<=0 else -1)"] + [f"v{i}" for i in range(46)]
    while len(pieces) > 1:
        pieces = [f"({pieces[i]}+{pieces[i+1]})" if i + 1 < len(pieces)
                  else pieces[i] for i in range(0, len(pieces), 2)]
    assert check(f"sum({pieces[0]} for x in range(n))", 14)[0] == 95
    # The stop, 48 coefficient names and 15 rate names fill 64 slots.
    chain = "1"
    for i in range(16):
        rate = f"rate{i}" if i else "0"
        chain = f"{rate} if a{i}*x*x+b{i}*x+c{i}!=0 else {chain}"
    check(f"sum({chain} for x in range(n))", 15)
    prefix = "sum(x0elsefor_"
    suffix = " if a*x*x+b*x+c>0 else 7 for x in range(n))"
    check(prefix + "z" * (1024 - len(prefix + suffix)) + suffix, 16)
    # Reuse the exact same source with different parameter values.
    repeated = "sum(before-x0 if a*x*x+b*x+c>0 else elsewhere for x in range(n))"
    for seed in range(8):
        check(repeated, seed)


if __name__ == "__main__":
    examples()
    boundaries()
    print("All conditional expression checks passed")
