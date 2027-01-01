"""Compare the complete reader result with a syntax tree and affine probes."""

import ast
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    gen = ast.parse(source.strip()).body[0].value.args[0]
    names = {}
    used = set()

    def visit(node, point=None):
        if isinstance(node, ast.Name):
            if node.id in names:
                i = names[node.id]
                return ("var", i) if point is None else point[i]
            used.add(node.id)
            return params[node.id]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        left = visit(node.left, point)
        right = visit(node.right, point)
        if point is None:
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            return op, left, right
        if isinstance(node.op, ast.Add):
            return left + right
        assert isinstance(node.op, ast.Mult)
        return left * right

    rows = []
    for i, clause in enumerate(gen.generators):
        stop = clause.iter.args[0]
        point = [0] * i
        offset = visit(stop, point)
        row = [offset]
        for j in range(i):
            point[j] = 1
            row.append(visit(stop, point) - offset)
            point[j] = 0
        assert 0 <= offset <= 10**15 and all(0 <= n <= 8 for n in row[1:])
        rows.append(tuple(row))
        names[clause.target.id] = i
    tree = visit(gen.elt)
    assert used == params.keys()
    return tuple(rows), tree


def identical(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            identical(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def cases():
    yield "sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}
    yield "sum(((-1000000)) for i in range(0))", {}
    yield "sum(1000000 for i in range(1000000000000000))", {}
    yield "sum(0 for anything in range(0))", {}
    yield "sum(1 for a in range(2) for b in range(3) for c in range(4))", {}
    yield "sum(i--3*-2 for i in range(7))", {}
    yield "sum( ((infor)) for infor in range ( forin + 1 ) )", {"forin": 9}
    yield "sum((k) for m in range(2) for k in range(8*m))", {}
    yield "sum(a-b-c-d-e for a in range(1) for b in range(a) for c in range(a+b) " \
          "for d in range(b+a+c+2) for e in range(d+c+b+a))", {}
    yield "sum(inx+inx2*inx_2 for inx in range(inx2 + inx_2))", {"inx2": 8, "inx_2": 12}
    for first, second, third in product("+-*", repeat=3):
        yield f"sum(i{first}-2{second}x{third}i for i in range(x))", {"x": 21}
    full = "1"
    for _ in range(5):
        full = "(" + full + "-" + full + ")"
    yield ("sum(" + full + " for x in range(n))").ljust(800), {"n": 10**15}
    yield "sum(x" + "-1" * 23 + " for x in range(1))", {}
    yield "sum(" + "*".join(["x"] * 9) + " for x in range(4))", {}

    rng = Random(616)
    pool = ("i", "inBox", "inBox2", "inBox_2", "before_in", "range4",
            "sum4", "for2", "inner", "inSum", "sum_", "for_", "In", "i0")

    def gap():
        return " " * rng.randrange(4)

    def spaced(tokens):
        return "".join(gap() + token for token in tokens) + gap()

    for size in range(1, 6):
        for case in range(80):
            indices = rng.sample(pool, size)
            a, b, c = indices[0], indices[-1], indices[size // 2]
            expr = (
                [a],
                ["(", "(", b, ")", ")"],
                ["weight"],
                ["(", a, "-", b, "+", "1", ")", "*", "weight"],
                ["-0", "-", "-3", "*", a, "-", b, "*", "-12"],
                [a, "*", b, "*", c, "*", a, "*", b],
                [a, "-", "(", b, "-", c, ")", "+", "weight", "*", "-1"],
                ["(", a, "+", b, ")", "*", "(", c, "-", "weight", ")"],
                [b, "-", a, "-", "weight", "+", "-1000000", "*", c],
                [a, "*", "(", b, "*", "(", c, "+", "2", ")", ")", "-", "-7"],
            )[case % 10]
            params = {"nrange": rng.randrange(10**12)}
            if "weight" in expr:
                params["weight"] = rng.choice((-1000000, -5, 0, 1, 1000000))
            source = gap() + "sum" + gap() + "(" + spaced(expr)
            for i, name in enumerate(indices):
                if i == 0:
                    stop = ["nrange"] if case % 2 else ["13", "+", "nrange"]
                elif i == 1:
                    stop = ([a], ["8", "*", a], [a, "+", "3", "*", a, "+", "2"],
                            ["nrange", "+", a])[case % 4]
                else:
                    prev = indices[i - 1]
                    stop = [prev, "+", "7", "*", a, "+", a, "+", "3", "+",
                            "nrange", "+", "2", "*", prev]
                source += " for " + gap() + name + gap() + " in " + gap()
                source += "range" + gap() + "(" + spaced(stop) + ")" + gap()
            yield source + ")" + gap(), params


if __name__ == "__main__":
    count = 0
    for source, params in cases():
        assert len(source) <= 800 and source.isascii() and source.isprintable()
        before = params.copy()
        expected = reference(source, params)
        actual = read(source, params)
        assert identical(actual, expected), (source, params, actual, expected)
        assert params == before
        count += 1
    assert count >= 330
    print(count, "exact reader comparisons passed")
