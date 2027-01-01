"""Compare the reader with a restricted syntax-tree walk."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import read


def reference(source, params):
    tree = ast.parse(source.strip(), mode="eval").body
    assert tree.func.id == "sum"
    generator, = tree.args
    positions = {}
    used = set()
    rows = []

    def leaf(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        assert isinstance(node, ast.Name)
        if node.id in positions:
            return ("var", positions[node.id])
        used.add(node.id)
        return params[node.id]

    def bound(node, row):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                bound(node.left, row)
                bound(node.right, row)
            else:
                assert isinstance(node.op, ast.Mult)
                row[1 + positions[node.right.id]] += node.left.value
        else:
            value = leaf(node)
            if type(value) is int:
                row[0] += value
            else:
                row[1 + value[1]] += 1

    def expression(node):
        if isinstance(node, ast.BinOp):
            symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            return (symbol, expression(node.left), expression(node.right))
        return leaf(node)

    for i, loop in enumerate(generator.generators):
        row = [0] * (i + 1)
        assert loop.iter.func.id == "range" and not loop.ifs
        bound(loop.iter.args[0], row)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(tuple(row))
        positions[loop.target.id] = i
    result = tuple(rows), expression(generator.elt)
    assert used == params.keys()
    return result


def check_case(source, params):
    assert len(source) <= 800 and source.isascii()
    original = params.copy()
    want = reference(source, params)
    got = read(source, params)
    assert params == original and got == want, (source, params, got, want)
    assert type(got) is tuple and type(got[0]) is tuple
    for row in got[0]:
        assert type(row) is tuple and all(type(v) is int for v in row)
    pending = [got[1]]
    while pending:
        node = pending.pop()
        if type(node) is int:
            continue
        assert type(node) is tuple and type(node[0]) is str
        if node[0] == "var":
            assert type(node[1]) is int
        else:
            pending.extend(node[1:])


def generated(rng, count):
    indices = ("i", "i1", "i_in", "before", "sumrange")[:count]
    params = {}

    def space():
        return " " * rng.randrange(3)

    def gap():
        return " " * rng.randint(1, 4)

    def formula(height, budget):
        if not height or rng.randrange(5) == 0:
            if budget and rng.randrange(2):
                word = rng.choice(indices)
            elif rng.randrange(2):
                word = rng.choice(("i_1", "inflow", "for_sum", "range1"))
                params.setdefault(word, rng.randint(-1000000, 1000000))
            else:
                word = str(rng.choice((-1000000, -27, -1, 0, 1, 63, 1000000)))
        else:
            op = rng.choice("+-*")
            left = right = budget
            if op == "*":
                left = rng.randint(0, budget)
                right = budget - left
            word = (formula(height - 1, left) + space() + op + space()
                    + formula(height - 1, right))
            word = "(" + space() + word + space() + ")"
        if rng.randrange(6) == 0:
            word = "(" + word + ")"
        return word

    text = space() + "sum" + space() + "(" + space() + formula(3, 10 - count)
    for i, name in enumerate(indices):
        terms = []
        if i == 0 or rng.randrange(2):
            if rng.randrange(2):
                terms.append("rangeSize")
                params.setdefault("rangeSize", rng.choice((0, 1, 123, 10**12)))
            else:
                terms.append(str(rng.choice((0, 1, 17, 10**12))))
        for prior in indices[:i]:
            if rng.randrange(3) == 0:
                terms.append(prior)
            else:
                terms.append(str(rng.randint(1, 7)) + space() + "*" + space() + prior)
            if rng.randrange(4) == 0:
                terms.append(prior)
        if rng.randrange(2):
            terms.append("2")
        rng.shuffle(terms)
        stop = (space() + "+" + space()).join(terms)
        text += (gap() + "for" + gap() + name + gap() + "in" + gap() + "range"
                 + space() + "(" + space() + stop + space() + ")")
    return text + space() + ")" + space(), params


def check():
    fixed = (
        ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}),
        ("  sum   ( (((before)))    for   before    in   range  ( 0 )  )  ", {}),
        ("sum(-0--2*-3+0*x*0 for x in range(1000000000000000))", {}),
        ("sum(x-y-z*2*3--7 for x in range(5) for y in range(x) for z in range(y+x))", {}),
        ("sum(x-(y-z)*(x+(-5)) for x in range(3) for y in range(1+x) for z in range(0))", {}),
        ("sum(-1*(i+-2)*(i1--1) for i in range(0) for i1 in range(i+i+6*i+2))", {}),
        ("sum(infor+forin*sumrange-0 for infor in range(inner) for forin in range(infor))",
         {"inner": 10**15, "sumrange": -1000000}),
        ("sum(2+3*4*5-6-7+8*(9-10*11) for x in range(2))", {}),
        ("sum((a-b)-(c-(d-e)) for a in range(n) for b in range(8*a)"
         " for c in range(b+a+1) for d in range(3*b+2*c+4*a+2)"
         " for e in range(1+d+4*b+5*c+0))", {"n": 17}),
        ("sum((x*x-x*x)*0 for x in range(n + offset + n + 9))", {"n": 13, "offset": -4}),
        ("sum(c for x in range(n))", {"c": 0, "n": 0}),
        ("sum(-1000000 for total in range(1))", {}),
        ("sum((-4)-(-4)-(2*-1)-(-0) for i in range(0))", {}),
    )
    for source, params in fixed:
        check_case(source, params)

    # A balanced tree with 32 leaves and an unparenthesized subtraction chain.
    tree = "x"
    for _ in range(5):
        tree = "(" + tree + "+" + tree + ")"
    check_case("sum(" + tree + " for x in range(1))", {})
    check_case("sum(" + "-".join(["x"] * 24) + " for x in range(3))", {})
    padded = "sum(x for x in range(0))"
    check_case(padded.rjust(800), {})

    rng = Random(360821)
    for count in range(1, 6):
        for _ in range(90):
            check_case(*generated(rng, count))
    # Expose every pair of adjacent operators without forced grouping.
    chains = 0
    for first in "+-*":
        for second in "+-*":
            for middle in ("i", "0", "-1", "(-1)", "(i-3)", "(i*-2+3)"):
                body = "i" + first + middle + second + "-5"
                check_case("sum(" + body + " for i in range(0))", {})
                chains += 1
    print(f"{len(fixed) + 3} fixed cases, {chains} chains and 450 generated expressions agree")


if __name__ == "__main__":
    check()
