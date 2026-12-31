"""Independent structural comparisons with the standard Python syntax tree."""

import ast
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reader import parse


OPS = {
    ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
    ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
    ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
}
BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}


def formula(node, positions):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.Subscript):
        return "col", positions[node.value.id], node.slice.value
    return BINARY[type(node.op)], formula(node.left, positions), formula(node.right, positions)


def reference(source):
    tree = ast.parse(source.strip(" "), mode="eval").body
    assert isinstance(tree, ast.Call) and tree.func.id == "sum"
    gen = tree.args[0]
    assert isinstance(gen, ast.GeneratorExp)
    names = tuple(clause.iter.id for clause in gen.generators)
    positions = {clause.target.id: i for i, clause in enumerate(gen.generators)}
    edges = []
    directions = set()
    for child, clause in enumerate(gen.generators[1:], 1):
        if not clause.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test = clause.ifs[0]
        left, right = test.left, test.comparators[0]
        backwards = positions[left.value.id] == child
        symbol = OPS[type(test.ops[0])]
        directions.add((symbol[0], backwards))
        if backwards:
            left, right = right, left
        parent = positions[left.value.id]
        assert parent < child == positions[right.value.id]
        edges.append((parent, left.slice.value, symbol[backwards], right.slice.value))
    return (names, tuple(edges), formula(gen.elt, positions)), directions, ast.dump(gen.elt)


def metrics(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    if op == "col":
        assert type(a) is type(b) is int and 0 <= b < 4
        return 1, 1, 1
    na, da, wa = metrics(a)
    nb, db, wb = metrics(b)
    return na + nb + 1, max(da, db) + 1, wa * wb if op == "*" else wa + wb


def compare(source):
    assert source.isascii() and len(source) <= 1024 and source.splitlines() == [source]
    expected, directions, signature = reference(source)
    actual = parse(source)
    assert type(actual) is tuple and actual == expected, (source, expected, actual)
    names, edges, expr = actual
    assert type(names) is type(edges) is tuple and 1 <= len(names) <= 8
    assert all(type(name) is str for name in names)
    for edge in edges:
        assert type(edge) is tuple and type(edge[2]) is str
        assert all(type(edge[k]) is int for k in (0, 1, 3))
    nodes, depth, width = metrics(expr)
    assert nodes <= 95 and depth <= 32 and width <= 64
    return directions, signature


def sample(seed):
    # These are parser inputs only. An identifying literal ensures distinct trees.
    rng = Random(seed)
    n = seed % 8 + 1
    rows = ("x", "Y__3", "beforefor", "iF", "T7_", "x01", "indexB", "items2")[:n]
    tables = ("TX", "Order_2", "A", "B1", "slot_4", "t", "ZZ", "sumdata")

    def gap():
        return rng.choice(("", "", " ", "   "))

    def field(name):
        return name + gap() + "[" + gap() + str(rng.randrange(4)) + gap() + "]"

    def arithmetic(depth):
        if depth == 0 or rng.randrange(5) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(("", "-" + gap())) + str(rng.randrange(100))
            return field(rng.choice(rows))
        text = arithmetic(depth - 1) + gap() + rng.choice("+-*") + gap() + arithmetic(depth - 1)
        return "(" + gap() + text + gap() + ")" if rng.randrange(2) else text

    text = "sum" + gap() + "(" + gap() + str(5000 + seed) + gap() + "+" + gap() + arithmetic(3)
    for i, row in enumerate(rows):
        text += " " + gap() + "for " + gap() + row + " " + gap() + "in " + gap() + tables[i]
        if i and rng.randrange(4):
            a, b = field(row), field(rows[rng.randrange(i)])
            if rng.randrange(2):
                a, b = b, a
            op = rng.choice(("<", "<=", ">", ">=", "==", "!="))
            text += " " + gap() + "if " + gap() + a + gap() + op + gap() + b
    return text + gap() + ")"


def check():
    examples = (
        "sum(0 for a in X)",
        "sum(- 1000000 for a in X for b in Y)",
        "sum(sum[3] - (case[2] - sum[3]) for sum in match for case in data if case[1]==sum[0])",
        "sum(a[0]*(a[1]*a[2]) - (a[0]*a[1])*a[2] for a in One)",
        "sum(1000000 - -0 for Q in x_8)",
        "sum(1-2-3*4*5+6*-7 for x in big)",
        "sum( ((z[3]))for r in Roots for a in Side for z in Other if z[0]!=r[3])",
        "  sum  ( ( t_1 [ 2 ] - - 5 ) * (A[0]+4) for A in First for t_1 in End if A[3] >= t_1 [0] ) ",
        "sum(f[0]+x[0]-f[0]for f in foobar for x in second if x[3]<f[1]for g in Third if f[1]==g[0])",
        "sum((" + "+".join(["a[3]"] * 8) + ")*(" + "-".join(["b[2]"] * 8) + ") for a in X for b in Y)",
        "sum(" + "-".join(["r[1]"] * 32) + " for r in R)",
        ("sum(" + "+".join(["*".join(["r[0]"] * 24)] * 2) + " for r in R)").ljust(1024),
    )
    for source in examples:
        compare(source)
    nested = "(" * 80 + "m[3]--1" + ")" * 80
    compare("sum(" + nested + "for m in many)")
    long_name = "X" + ("_0123" * 65)
    compare("sum(" + long_name + "[3]for row in A for " + long_name
            + " in b7 if row[0]<=" + long_name + "[2])")
    for op, reverse in OPS.values():
        for gap in ("", "  "):
            for a in range(4):
                b = 3 - a
                source = f"sum(a[{a}]*b[{b}]for a in Alpha for b in Beta if b[{b}]{gap}{op}{gap}a[{a}])"
                compare(source)
                assert parse(source)[1] == ((0, a, reverse, b),)
    covered = set()
    forms = set()
    for seed in range(384):
        directions, signature = compare(sample(seed))
        covered.update(directions)
        forms.add(signature)
    assert len(forms) == 384
    assert covered == {(pair[0], side) for pair in OPS.values() for side in (False, True)}
    assert parse(examples[0]) == (("X",), (), 0)
    print("Passed 384 distinct formulas, both directions of all comparisons and boundary cases.")


if __name__ == "__main__":
    check()
