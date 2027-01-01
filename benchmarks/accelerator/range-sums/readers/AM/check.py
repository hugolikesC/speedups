"""Differential checks against syntax trees for fixed and generated inputs."""

import ast
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    outer = ast.parse(source.strip()).body[0].value
    assert outer.func.id == "sum" and len(outer.args) == 1
    body = outer.args[0]
    assert isinstance(body, ast.GeneratorExp) and 1 <= len(body.generators) <= 5
    indices = {}
    used = set()
    rows = []

    def add(node, row):
        if isinstance(node, ast.Constant):
            row[0] += node.value
        elif isinstance(node, ast.Name):
            if node.id in params:
                used.add(node.id)
                row[0] += params[node.id]
            else:
                row[1 + indices[node.id]] += 1
        elif isinstance(node.op, ast.Add):
            add(node.left, row)
            add(node.right, row)
        else:
            assert isinstance(node.op, ast.Mult) and node.left.value > 0
            row[1 + indices[node.right.id]] += node.left.value

    for loop in body.generators:
        assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
        assert loop.target.id not in indices and loop.target.id not in params
        row = [0] * (1 + len(indices))
        add(loop.iter.args[0], row)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(tuple(row))
        indices[loop.target.id] = len(indices)

    def visit(node):
        # Return the independent tree and its node count, depth and degree.
        if isinstance(node, ast.Name):
            if node.id in indices:
                return ("var", indices[node.id]), 1, 1, 1
            used.add(node.id)
            assert abs(params[node.id]) <= 1000000
            return params[node.id], 1, 1, 0
        if isinstance(node, ast.Constant):
            assert 0 <= node.value <= 1000000
            return node.value, 1, 1, 0
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert 0 <= node.operand.value <= 1000000
            return -node.operand.value, 1, 1, 0
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        a, na, ha, da = visit(node.left)
        b, nb, hb, db = visit(node.right)
        degree = da + db if op == "*" else max(da, db)
        return (op, a, b), na + nb + 1, max(ha, hb) + 1, degree

    tree, size, depth, degree = visit(body.elt)
    assert size <= 63 and depth <= 24 and degree + len(rows) <= 10
    assert used == set(params)
    return tuple(rows), tree


def same_types(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same_types(a, b)


def check(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    before = params.copy()
    expected = reference(source, params)
    actual = read(source, params)
    assert params == before
    assert actual == expected, (source, params, actual, expected)
    same_types(actual, expected)


def fixed():
    yield "sum(0 for i in range(0))", {}
    yield "sum(-1000000 for A in range(1000000000000000))", {}
    yield "sum(  unit  for q in range(2 + 3))", {"unit": 0}
    yield "sum(i--2*-3+0*i for i in range(n))", {"n": 20}
    yield "sum((i-1)*(i+1)*i-2-3 for i in range(2))", {}
    yield "sum(((((x)))) for x in range ( 1 ))  ", {}
    yield "sum(a-(b-(a-b))*-2 for a in range(4) for b in range(a))", {}
    yield "sum(0*(z+0)-0 for z in range(n+n+1))", {"n": 23}
    yield "sum(-0- -0 * -2 for i in range(5))", {}
    yield "sum(i_1 for i in range(3) for i_1 in range(4*i+i+3*i))", {}
    yield (
        "   sum  (   (before + in1) * (sumx - range_in) - forfeit"
        "   for   before    in   range  ( count  ) "
        " for in1 in  range(2 + before)  for  sumx in range(in1 + 3*before + 5)"
        " for  range_in in  range ( 7 * in1 + 0 + sumx + in1 + before )"
        " for forfeit in range( 3*sumx + count + range_in + 8*before )   )  ",
        {"count": 1000000000000},
    )
    yield (
        "sum(neg-x*-1--2 for x in range(1000000+neg) for y in range(x+neg+1000000))",
        {"neg": -1000000},
    )
    # Exercise maximum tree size without making a deep left chain.
    expr = "1"
    for _ in range(5):
        expr = "(" + expr + "+" + expr + ")"
    yield ("sum(" + expr + " for i in range(0))").ljust(800), {}
    yield "sum(x" + "-1" * 23 + " for x in range(2))", {}
    yield "sum(" + "*".join(["x"] * 9) + " for x in range(2))", {}


def regrouped():
    suffix = " for i in range(7) for j in range(i + 3*i))"
    for a in "+-*":
        for b in "+-*":
            for c in "+-*":
                yield f"sum(i{a}-2{b}j{c}0" + suffix, {}
                yield f"sum((i{a}-2){b}(j{c}0)" + suffix, {}
                yield f"sum(i{a}(-2{b}(j{c}0))" + suffix, {}


def rebound():
    source = "sum(rate*i+rate*j for i in range(size+1) for j in range(i+size))"
    params = {}
    for size, rate in ((0, 0), (23, -12), (10**15 - 1, 1000000), (0, 0)):
        params.update(size=size, rate=rate)
        yield source, params


def sample(rng, count):
    def spaces(required=0):
        return " " * rng.randint(required, 3)

    def binary(a, op, b):
        return a + spaces() + op + spaces() + b

    def group(text):
        return "(" + spaces() + text + spaces() + ")"

    names = rng.choice((
        ("i", "i1", "i_1", "I", "i_"),
        ("before", "inlet", "sumx", "rangeEnd", "for_in"),
        ("x0", "x00", "x0_", "x0_A", "x0_a"),
    ))[:count]
    params = {"nBound": rng.choice((0, 1, 10**12, 10**15 - 7)),
              "in_for_sum": rng.choice((-1000000, -1, 0, 1, 1000000))}
    parts = [rng.choice(names) for _ in range(rng.randint(1, 5))]
    parts.extend(("in_for_sum", "-" + str(rng.randint(0, 1000000))))
    parts.extend(str(rng.randint(0, 10)) for _ in range(rng.randint(0, 4)))
    rng.shuffle(parts)
    while len(parts) > 1:
        i = rng.randrange(len(parts) - 1)
        merged = binary(parts[i], rng.choice("+-*"), parts[i + 1])
        parts[i:i + 2] = [group(merged) if rng.randrange(2) else merged]
    text = parts[0]
    for index, name in enumerate(names):
        if index == 0:
            terms = ["nBound", str(rng.randrange(8))]
        else:
            terms = [str(rng.randrange(31))]
            for prior in names[:index]:
                weight = rng.randint(1, 7)
                terms.append(prior if weight == 1 else binary(str(weight), "*", prior))
                if rng.randrange(3) == 0:
                    terms.append(prior)
        rng.shuffle(terms)
        stop = (spaces() + "+" + spaces()).join(terms)
        text += spaces(1) + "for" + spaces(1) + name + spaces(1) + "in" + spaces(1)
        text += "range" + spaces() + group(stop)
    return spaces() + "sum" + spaces() + group(text) + spaces(), params


if __name__ == "__main__":
    tested = 0
    for examples in (fixed(), regrouped(), rebound()):
        for source, params in examples:
            check(source, params)
            tested += 1
    rng = Random(61013)
    for count in range(1, 6):
        for _ in range(90):
            check(*sample(rng, count))
            tested += 1
    print(f"Matched the independent syntax tree on {tested} valid sums")
