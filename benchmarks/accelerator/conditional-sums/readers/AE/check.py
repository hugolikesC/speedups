"""Nonexecuting comparison with Python's syntax tree on valid inputs."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


ARITH = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARE = {
    ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
    ast.GtE: ">=", ast.Gt: ">",
}


def reference(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return (ARITH[type(node.op)], reference(node.left, params),
                reference(node.right, params))
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert len(test.ops) == 1 and test.comparators[0].value == 0
    names = sorted((part.col_offset, part.id) for part in ast.walk(test.left)
                   if isinstance(part, ast.Name) and part.id != "x")
    assert len(names) == len({name for _, name in names}) == 3
    a, b, c = (params[name] for _, name in names)
    return ("if", COMPARE[type(test.ops[0])], a, b, c,
            reference(node.body, params), reference(node.orelse, params))


def shape(tree):
    if type(tree) is not tuple:
        assert tree == "x" or type(tree) is int and abs(tree) <= 10**6
        return 1, 1, int(tree == "x")
    nl, hl, dl = shape(tree[-2])
    nr, hr, dr = shape(tree[-1])
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for child, wanted in zip(actual, expected):
            exact(child, wanted)
    else:
        assert actual == expected, (actual, expected)


def verify(source, available):
    assert source.isascii() and len(source) <= 1024 and "\n" not in source
    call = ast.parse(source).body[0].value
    generator = call.args[0]
    assert call.func.id == "sum" and isinstance(generator, ast.GeneratorExp)
    clause, = generator.generators
    assert clause.target.id == "x" and clause.iter.func.id == "range"
    assert clause.iter.args[0].id == "n" and not clause.ifs
    params = {node.id: available[node.id] for node in ast.walk(generator)
              if isinstance(node, ast.Name) and node.id not in ("x", "range")}
    assert len(params) <= 64
    assert 0 <= params["n"] <= 10**15
    assert all(type(v) is int and abs(v) <= 10**30 for v in params.values())
    saved = params.copy()
    expected = (params["n"], reference(generator.elt, params))
    size, height, degree = shape(expected[1])
    assert size <= 95 and height <= 24 and degree <= 8
    actual = parse(source, params)
    assert saved == params
    exact(actual, expected)
    return actual


def expressions(p, q, r):
    return (
        f"4*x+fee if {p} else rate",
        f"-1000000 if {p} else 1000000",
        f"x--9*-3-x if {p} else -7*rate*fee",
        f"0*(x+1 if {p} else fee)+rate-(-0)",
        f"(x if {p} else -3)*(x+1)-x*(rate-fee)",
        f"(x-1 if {p} else x+1) if {q} else rate",
        f"x if {p} else fee if {q} else rate if {r} else -5",
        f"((x+2 if {p} else fee)*(x if {q} else 7)) if {r} else x--8",
        f"(x*x*x*x if {p} else rate)*((x*x)*(x*x))",
        f"(fee if {p} else rate)-(fee if {p} else rate)",
        f"x-(fee-rate)-x if {p} else fee-(rate-x)-x",
        f"((fee))if({p})else((x)*(-11))",
    )


def variations():
    comparisons = tuple(COMPARE.values())
    for i, op in enumerate(comparisons):
        for k in range(8):
            sign = -1 if k % 2 else 1
            values = {
                "n": (0, 1, 700, 10**15)[k % 4],
                "a0": sign * 10**30,
                "before": -sign * 10**30,
                "c_0": 0 if k < 4 else sign * 10**30,
                "shift": k - 3, "x2": -k, "forCost": sign,
                "ifRate": 0, "fee0else": 1, "X": -12,
                "fee": sign * 10**6, "rate": -sign * (i + 1),
            }
            space = ("", " ", "   ", "")[k % 4]
            right_space = ("", "  ", "", " ")[k % 4]

            def predicate(a, b, c, relation):
                parts = (a, "*", "x", "*", "x", "+", b, "*", "x", "+", c, relation)
                return space.join(parts) + right_space + "0"

            p = predicate("a0", "before", "c_0", op)
            q = predicate("shift", "x2", "forCost", comparisons[(i + 2) % 6])
            r = predicate("ifRate", "fee0else", "X", comparisons[(i + 5) % 6])
            for body in expressions(p, q, r):
                if k & 2:
                    body = body.replace("-", " - ").replace("+", "  + ")
                if k & 4:
                    source = f"sum  (  ({body})for   x  in   range ( n )  )"
                else:
                    source = f"sum({body} for x in range(n))"
                yield source, values


def extremes():
    values = {"n": 10**15, "a": 1, "b": -4, "c": 3}
    body = "(-7 if a*x*x+b*x+c>=0 else 4)*x--2"
    source = f"sum({body} for x in range(n))"
    old = verify(source, values)
    expected = (10**15, ("-", ("*", ("if", ">=", 1, -4, 3, -7, 4), "x"), -2))
    exact(old, expected)
    values.update(a=-10**30, b=0, c=10**30, n=0)
    verify(source, values)
    exact(old, expected)
    body = "x if (((a*x*x)+(b*x)+(c))<=(0)) else -2"
    verify("sum(" + "(" * 90 + body + ")" * 90 + " for x in range(n))", values)

    # Two 47-node branches, each with 23 levels, under a single condition.
    branch = "(x+2)-(3+x)" + "-1" * 20
    source = f"sum({branch} if a*x*x+b*x+c==0 else {branch} for x in range(n))"
    source = source.replace(" for x", " " * (1024 - len(source)) + " for x")
    assert len(source) == 1024
    assert shape(verify(source, values)[1]) == (95, 24, 1)

    # Three new names per test and n exhaust the parameter allowance.
    values = {"n": 17}
    body = "x"
    for i in range(21):
        a, b, c = f"A{i}", f"B{i}", f"C{i}"
        values.update({a: i + 1, b: -i, c: 10**30 - i})
        body = f"{i} if {a}*x*x+{b}*x+{c}!=0 else {body}"
    assert len(values) == 64
    verify(f"sum({body} for x in range(n))", values)


if __name__ == "__main__":
    count = 0
    for text, params in variations():
        verify(text, params)
        count += 1
    assert count >= 360
    extremes()
    print(f"Passed {count} independent syntax comparisons and boundary cases")
