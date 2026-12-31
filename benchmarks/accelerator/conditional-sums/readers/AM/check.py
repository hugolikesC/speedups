"""Use Python syntax data to check the independent token reader."""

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


def convert(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return (ARITHMETIC[type(node.op)], convert(node.left, params), convert(node.right, params))

    assert isinstance(node, ast.IfExp)
    predicate = node.test
    op, = predicate.ops
    zero, = predicate.comparators
    assert isinstance(zero, ast.Constant) and zero.value == 0
    names = sorted((part.col_offset, part.id) for part in ast.walk(predicate.left)
                   if isinstance(part, ast.Name) and part.id != "x")
    assert len(names) == 3 and len({name for _, name in names}) == 3
    a, b, c = (params[name] for _, name in names)
    return ("if", COMPARISONS[type(op)], a, b, c,
            convert(node.body, params), convert(node.orelse, params))


def shape(tree):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        assert len(tree) == 7 and type(tree[1]) is str
        assert all(type(c) is int and abs(c) <= 10**30 for c in tree[2:5])
    else:
        assert len(tree) == 3
    n1, d1, p1 = shape(tree[-2])
    n2, d2, p2 = shape(tree[-1])
    return n1 + n2 + 1, 1 + max(d1, d2), p1 + p2 if tree[0] == "*" else max(p1, p2)


def verify(source, supplied):
    assert source.isascii() and len(source) <= 1024 and "\n" not in source
    parsed = ast.parse(source)
    call = parsed.body[0].value
    assert call.func.id == "sum"
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    names = {part.id for part in ast.walk(parsed) if isinstance(part, ast.Name)}
    names.difference_update(("x", "sum", "range"))
    inputs = {k: v for k, v in supplied.items() if k in names}
    assert set(inputs) == names and len(inputs) <= 64
    assert 0 <= inputs["n"] <= 10**15
    saved = inputs.copy()
    expected = (inputs["n"], convert(generator.elt, inputs))
    actual = parse(source, inputs)
    assert inputs == saved
    assert type(actual) is tuple and type(actual[0]) is int
    assert actual == expected, (source, actual, expected)
    size, depth, degree = shape(actual[1])
    assert size <= 95 and depth <= 24 and degree <= 8
    return size, depth, degree


def variations():
    formulas = (
        "x+tariff*3 if {g} else -7",
        "(x-4-2*fee_if)*(offset+(-12 if {g} else x))",
        "(-4*x if {g} else x*-3 if {h} else tariff)-x*2",
        "(elsewhere if {h} else -8) if {g} else (x if {h} else 0)",
        "(x)if({g})else(-1)",
        "((x if {g} else -2)*(x if {h} else 3))+x*(4-2)",
        "0*(fee_if if {g} else 0)+tariff-tariff",
        "x--12*3-x if {g} else x-(x--0)",
        "(- 1000000 if {g} else 1000000) * - 1",
        "x*x*x*x*x*x*x*(x if {g} else 1)",
        "((x if {h} else 5) if {g} else -1) if {g} else 2",
        "x if {g} else 7 if {h} else -9 if {g} else x",
    )
    predicates = (
        "a1*x*x+b2*x+c3{op}0",
        "(((a1*x)*x + (b2*x) + c3) {op} (0))",
        "a1  *  x*x + b2 *x  +c3   {op}   0",
        "((a1)*x*(x)+(b2)*x+(c3)){op}((0))",
    )
    limits = (0, 1, 2, 23, 10**15 - 1, 10**15, 101, 10**9)
    relations = tuple(COMPARISONS.values())
    count = 0
    for k, op in enumerate(relations):
        for j, n in enumerate(limits):
            sign = 1 if j % 2 == 0 else -1
            params = dict(n=n, a1=sign * (10**30 if j < 4 else 1),
                          b2=-sign * 10**30, c3=sign * (10**30 - j),
                          slope=0, rate=(j - 3) * sign, credit=j - 3,
                          tariff=-sign * 10**6, fee_if=sign, offset=13, elsewhere=-11)
            g = predicates[j % 4].format(op=op)
            h = "slope*x*x+rate*x+credit" + relations[(k + j) % 6] + "0"
            for formula in formulas:
                body = formula.format(g=g, h=h)
                if j % 3:
                    source = "sum(" + body + " for x in range(n))"
                else:
                    source = "sum ( (" + body + ")for  x  in  range ( n ) )"
                verify(source, params)
                count += 1
    assert count == 576


def boundaries():
    values = dict(n=10**15, a=3, b=-4, c=1)
    unit = "(x if a*x*x+b*x+c>=0 else -1)"
    deep = "sum(" + unit + "+x" * 22 + " for x in range(n))"
    assert verify(deep, values)[1] == 24
    nested = "sum(" + "(" * 160 + unit + ")" * 160 + " for x in range(n))"
    verify(nested, values)
    assert verify("sum(x*x*x*x*x*x*x*" + unit + " for x in range(n))", values)[2] == 8

    # Twenty-one predicates use 63 different coefficients. Balanced
    # additions of six more constants bring the node count to exactly 95.
    params = {"n": 0}
    terms = []
    for i in range(21):
        params[f"a{i}"] = i + 1
        params[f"b{i}"] = -i
        params[f"c{i}"] = 2 * i
        terms.append(f"(x if a{i}*x*x+b{i}*x+c{i}<0 else 1)")
    terms.extend(["2"] * 6)
    while len(terms) > 1:
        paired = ["(" + a + "+" + b + ")" for a, b in zip(terms[::2], terms[1::2])]
        if len(terms) % 2:
            paired.append(terms[-1])
        terms = paired
    source = "sum(" + terms[0] + " for x in range(n))"
    assert len(params) == 64 and len(source) <= 1024
    source = source.replace(" for ", " " * (1024 - len(source)) + " for ")
    assert len(source) == 1024 and verify(source, params)[0] == 95


def parameter_changes():
    source = ("sum(x1--1 if (p_a*x*x+p_b*x+p_c)<=0 "
              "else (x1--1)*n1 for x in range(n))")
    params = {}
    saved = []
    for j, sign in enumerate((1, -1, 1, -1)):
        a = sign * 10**30
        b = -sign * j
        c = -a
        params.update(n=j, p_a=a, p_b=b, p_c=c, x1=sign, n1=-j)
        left = ("-", sign, -1)
        expected = (j, ("if", "<=", a, b, c, left, ("*", left, -j)))
        verify(source, params)
        saved.append((parse(source, params), expected))
    params.clear()
    for actual, expected in saved:
        assert actual == expected


if __name__ == "__main__":
    variations()
    boundaries()
    parameter_changes()
