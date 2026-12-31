"""Read the same valid examples independently as Python syntax data."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


ARITHMETIC = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARISONS = {
    ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
    ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">",
}


def oracle(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -oracle(node.operand, params)
    if isinstance(node, ast.BinOp):
        return (ARITHMETIC[type(node.op)], oracle(node.left, params),
                oracle(node.right, params))
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    assert isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value == 0
    names = sorted(
        (v.col_offset, v.id) for v in ast.walk(test.left)
        if isinstance(v, ast.Name) and v.id != "x"
    )
    assert len(names) == len({name for _, name in names}) == 3
    a, b, c = (params[name] for _, name in names)
    return ("if", COMPARISONS[type(test.ops[0])], a, b, c,
            oracle(node.body, params), oracle(node.orelse, params))


def dimensions(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        assert len(expr) == 7 and type(expr[1]) is str
        assert all(type(v) is int and abs(v) <= 10**30 for v in expr[2:5])
    else:
        assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    n1, h1, d1 = dimensions(expr[-2])
    n2, h2, d2 = dimensions(expr[-1])
    return n1 + n2 + 1, max(h1, h2) + 1, d1 + d2 if expr[0] == "*" else max(d1, d2)


def verify(source, values):
    assert source.isascii() and len(source) <= 1024
    call = ast.parse(source).body[0].value
    generator = call.args[0]
    assert isinstance(generator, ast.GeneratorExp)
    keys = {v.id for v in ast.walk(generator) if isinstance(v, ast.Name)} - {"range", "x"}
    params = {key: value for key, value in values.items() if key in keys}
    assert params.keys() == keys and len(params) <= 64
    assert 0 <= params["n"] <= 10**15
    snapshot = params.copy()
    expected = (params["n"], oracle(generator.elt, params))
    actual = parse(source, params)
    assert params == snapshot and actual == expected, (source, expected, actual)
    assert type(actual) is tuple and type(actual[0]) is int
    count, depth, degree = dimensions(actual[1])
    assert count <= 95 and depth <= 24 and degree <= 8
    return actual


def variations():
    formulas = (
        "4*x + offset if {p} else rate",
        "1000000 if {p} else - 1000000",
        "x-x-3+-4*5*x if {p} else x--9*fee",
        "(x+(fee if {p} else rate))*(-5+x)",
        "(x if {p} else -1) if {q} else offset",
        "x if {p} else rate if {q} else -19",
        "fee*(x if {p} else (rate if {q} else -3))-offset",
        "(fee if {p} else rate)*(offset if {q} else x)",
        "x*x*x*x*x*x*x*x if {p} else rate-rate*0",
        "before2for--8 if {p} else (call0else+gift3if)*-2",
        "(((x-((fee-offset)))*(-7))) if {p} else -0",
        "((fee if {q} else x) if {p} else rate)+((x))",
    )
    ops = ("<", "<=", "==", "!=", ">=", ">")
    examples = set()
    for i, op in enumerate(ops):
        for style in range(6):
            space = " " * (style % 3)
            def guard(a, b, c, relation):
                pieces = (a, "*", "x", "*", "x", "+", b, "*", "x", "+", c, relation, "0")
                return space.join(pieces)
            p = guard("A2", "B_3", "C0", op)
            q = guard("base", "slope", "cutoff", ops[(i + style + 1) % len(ops)])
            for j, form in enumerate(formulas):
                body = "(" * style + form.format(p=p, q=q) + ")" * style
                source = f"sum{space}({space}{body} for x in range{space}({space}n ) )"
                values = {
                    "n": (0, 1, 97, 10**15)[(i + j + style) % 4],
                    "A2": 10**30, "B_3": -10**30, "C0": 10**30 - j,
                    "base": style - 2, "slope": -42, "cutoff": 0,
                    "offset": -1_000_000, "rate": 1_000_000, "fee": 17,
                    "before2for": 41, "call0else": -31, "gift3if": 8,
                }
                verify(source, values)
                verify(source, {k: v if k == "n" else -v for k, v in values.items()})
                examples.add(source)
    assert len(examples) == 432


def boundaries():
    values = {"a": 3, "b": -7, "c": 2, "n": 50, "fee": 11}
    source = "sum(7-x-2*-3 if a*x*x+b*x+c!=0 else -6*x+fee for x in range(n))"
    assert verify(source, values) == (
        50, ("if", "!=", 3, -7, 2, ("-", ("-", 7, "x"), ("*", 2, -3)),
             ("+", ("*", -6, "x"), 11))
    )
    verify("sum((x)if(((a*x)*x+(b*x)+(c))<=(0))else(-3)for x in range(n))", values)
    verify("sum(x if a*x*x+b*x+c>((0)) else x- - 4 for x in range(n))", values)
    for op in COMPARISONS.values():
        predicate = f"((((a)*(x)*x+((b)*x))+(c)){op}((0)))"
        body = f"((- 3)*x)if{predicate}else(fee--4)"
        verify(f"sum(9*({body})-2+x*3*4 for x in range(n))", values)
        verify(f"sum(({body})if{predicate}else(-7) for x in range(n))", values)
        verify(f"sum(fee if {predicate} else {body} for x in range(n))", values)
    deep = "x" + "-1" * 22 + " if a*x*x+b*x+c<0 else -8"
    nested = "sum(" + "(" * 160 + deep + ")" * 160 + " for x in range(n))"
    assert dimensions(verify(nested, values)[1])[1] == 24
    branches = "".join(f"{i} if a*x*x+b*x+c<0 else " for i in range(23))
    chain = f"sum({branches}fee for x in range(n))"
    assert dimensions(verify(chain, values)[1]) == (47, 24, 0)

    # Six sums of eight charges, with five different pricing conditions.
    # This reaches 95 nodes, 64 parameters and 1024 bytes simultaneously.
    fields = {f"cost{i}": i - 23 for i in range(48)}
    fields["n"] = 10**15
    parts = []
    for j in range(6):
        parts.append("+".join(f"cost{i}" for i in range(8*j, 8*j + 8)))
        if j < 5:
            fields.update({f"a{j}": 1, f"b{j}": -j, f"c{j}": 5})
            parts.append(f" if a{j}*x*x+b{j}*x+c{j}>=0 else ")
    text = "".join(parts) + " for x in range(n))"
    source = "sum(" + text.rjust(1020)
    assert len(fields) == 64 and len(source) == 1024
    assert dimensions(verify(source, fields)[1])[0] == 95


if __name__ == "__main__":
    variations()
    boundaries()
