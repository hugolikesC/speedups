"""Compare exact trees and integer rows with an independent syntax-tree walk."""

import ast
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    assert len(source) <= 800 and source.isascii() and source.isprintable()
    assert all(type(value) is int for value in params.values())
    call = ast.parse(source.strip()).body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    assert 1 <= len(generator.generators) <= 5
    names = []
    used = set()
    rows = []

    def linear(node):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                return tuple(x + y for x, y in zip(linear(node.left), linear(node.right)))
            assert isinstance(node.op, ast.Mult) and isinstance(node.left, ast.Constant)
            assert node.left.value > 0 and node.right.id in names
            return tuple(node.left.value * x for x in linear(node.right))
        if isinstance(node, ast.Name) and node.id in names:
            return (0,) + tuple(int(node.id == key) for key in names)
        if isinstance(node, ast.Constant):
            number = node.value
        else:
            assert isinstance(node, ast.Name)
            used.add(node.id)
            number = params[node.id]
        return (number,) + (0,) * len(names)

    for loop in generator.generators:
        assert not loop.ifs and loop.iter.func.id == "range"
        stop, = loop.iter.args
        row = linear(stop)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(row)
        name = loop.target.id
        assert name not in names and name not in params
        names.append(name)

    nodes = 0

    def tree(node, depth=1):
        nonlocal nodes
        nodes += 1
        assert depth <= 24
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            x, a = tree(node.left, depth + 1)
            y, b = tree(node.right, depth + 1)
            return (op, x, y), a + b if op == "*" else max(a, b)
        if isinstance(node, ast.Name):
            if node.id in names:
                return ("var", names.index(node.id)), 1
            used.add(node.id)
            value = params[node.id]
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            nodes += 1
            assert depth < 24
            value = -node.operand.value
        else:
            assert isinstance(node, ast.Constant)
            value = node.value
        assert abs(value) <= 1_000_000
        return value, 0

    expr, degree = tree(generator.elt)
    assert nodes <= 63 and degree + len(names) <= 10
    assert used == set(params)
    return tuple(rows), expr


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def check(source, params, hand=None):
    before = params.copy()
    expected = reference(source, params)
    if hand is not None:
        exact(expected, hand)
    actual = read(source, params)
    assert params == before
    assert actual == expected, (source, params, actual, expected)
    exact(actual, expected)


def edges():
    check("sum((i-j+1)*c for i in range(n) for j in range(i+1))",
          {"n": 10**12, "c": -3},
          (((10**12,), (1, 1)), ("*", ("+", ("-", ("var", 0), ("var", 1)), 1), -3)))
    check("sum(0--1--2 for i in range(0))", {}, (((0,),), ("-", ("-", 0, -1), -2)))
    check("sum((-0) * (value) for before in range(1))", {"value": 0})
    check(" sum  ( ( p )   for   inrange   in   range   (p) )  ".ljust(800), {"p": 0})
    check("sum(i*-2*(j--4) - (i-(j-1)) for i in range(5) for j in range(i))", {})
    check("sum( a*b*c*d*e for a in range(4) for b in range(a+1) for c in range(0) "
          "for d in range(b+c) for e in range(8*d+8*c+8*b+8*a+1000000000000000))", {})
    check(" sum ( (before + (inrange * -3)) - (sum1 - sum1) "
          "for  before  in  range (large) for inrange in range(4 * before+before+3*before) "
          "for sum1 in range (2 + inrange + before + inrange + width) ) ",
          {"large": 10**15, "width": 0})
    check("sum(-1000000 + index * rate - -1000000 for index in range(amount + 2))",
          {"rate": -1_000_000, "amount": 10**15 - 2})
    check("sum(" + "-".join(["entry"] * 24) + " for entry in range(1))", {})
    term = "i"
    for _ in range(5):
        term = "(" + term + "+" + term + ")"
    check("sum(" + term + " for i in range(9))", {})
    check("sum(" + "(" * 20 + "-1" + ")" * 20 + " for i in range(0))", {})


def generated():
    rng = Random(6107)
    pool = ("i", "i1", "i_1", "I", "inrange", "within", "for2", "range3",
            "sumIn", "inform", "line_for_in", "inrangeinrange")

    def space():
        return " " * rng.randrange(3)

    def gap():
        return " " * rng.randrange(1, 4)

    for trial in range(450):
        names = rng.sample(pool, 1 + trial % 5)
        params = {}
        clauses = []
        for i, name in enumerate(names):
            terms = []
            if not i or rng.randrange(3):
                if rng.randrange(2):
                    key = "size" + str(i)
                    params[key] = rng.choice((0, 1, 10**12, 73))
                    terms.append(key)
                else:
                    terms.append(str(rng.choice((0, 1, 2, 91, 10**13))))
            if i:
                for index in rng.sample(names[:i], rng.randint(1, i)):
                    weight = rng.randrange(1, 9)
                    if weight == 1:
                        terms.append(index)
                    else:
                        terms.append(str(weight) + space() + "*" + space() + index)
            if rng.randrange(2):
                terms.append("1")
            rng.shuffle(terms)
            stop = (space() + "+" + space()).join(terms)
            clauses.append(gap() + "for" + gap() + name + gap() + "in" + gap()
                           + "range" + space() + "(" + space() + stop + space() + ")")

        parts = []
        for _ in range(rng.randint(1, 5)):
            choice = rng.randrange(5)
            if choice < 2:
                leaf = rng.choice(names)
            elif choice == 2:
                leaf = rng.choice(("pricing", "for_sum", "rangeValue"))
                params[leaf] = rng.choice((-1_000_000, -21, 0, 1, 1_000_000))
            else:
                leaf = rng.choice(("-0", "0", "1", "-1", "-743", "1000000"))
            parts.append("(" + space() + leaf + space() + ")" if rng.randrange(3) == 0 else leaf)
        while len(parts) > 1:
            i = rng.randrange(len(parts) - 1)
            text = parts[i] + space() + rng.choice("+-*") + space() + parts[i + 1]
            if rng.randrange(2):
                text = "(" + text + ")"
            parts[i:i + 2] = [text]
        source = (space() + "sum" + space() + "(" + space() + parts[0]
                  + "".join(clauses) + space() + ")" + space())
        check(source, params)


if __name__ == "__main__":
    edges()
    generated()
    print("Verified edge examples and 450 generated expressions against independent trees")
