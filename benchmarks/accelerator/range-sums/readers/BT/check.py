"""Compare the local reader with a separate syntax-tree interpretation."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    call = ast.parse(source.strip(), mode="eval").body
    assert call.func.id == "sum" and len(call.args) == 1
    query = call.args[0]
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 5
    slots = {}
    used = set()

    def atom(node):
        if isinstance(node, ast.Name):
            if node.id in slots:
                return ("var", slots[node.id])
            used.add(node.id)
            return params[node.id]
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        assert isinstance(node, ast.Constant) and type(node.value) is int
        return node.value

    def stop(node):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                return tuple(x + y for x, y in zip(stop(node.left), stop(node.right)))
            assert isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Name)
            return tuple(node.left.value * x for x in stop(node.right))
        value = atom(node)
        if type(value) is int:
            return (value,) + (0,) * len(slots)
        return (0,) + tuple(int(value[1] == i) for i in range(len(slots)))

    def expression(node):
        if not isinstance(node, ast.BinOp):
            value = atom(node)
            if type(value) is int:
                assert abs(value) <= 1000000
            return value
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return op, expression(node.left), expression(node.right)

    bounds = []
    for i, loop in enumerate(query.generators):
        assert loop.iter.func.id == "range" and not loop.ifs
        row = stop(loop.iter.args[0])
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])
        bounds.append(row)
        assert loop.target.id not in slots and loop.target.id not in params
        slots[loop.target.id] = i
    tree = expression(query.elt)
    assert used == set(params)
    return tuple(bounds), tree


def inspect_tree(tree):
    if type(tree) is int:
        return 1, 1, 0
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int
        return 1, 1, 1
    op, left, right = tree
    assert op in ("+", "-", "*")
    count1, depth1, deg1 = inspect_tree(left)
    count2, depth2, deg2 = inspect_tree(right)
    degree = deg1 + deg2 if op == "*" else max(deg1, deg2)
    return 1 + count1 + count2, 1 + max(depth1, depth2), degree


def compare(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    expected = reference(source, params)
    before = params.copy()
    actual = read(source, params)
    assert type(actual) is tuple and actual == expected, (source, actual, expected)
    assert before == params
    bounds, tree = actual
    assert type(bounds) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in bounds)
    count, depth, degree = inspect_tree(tree)
    assert count <= 63 and depth <= 24 and degree + len(bounds) <= 10


def patterns():
    rng = Random(610)
    identifiers = ("before1", "in_range", "sum12", "inform", "rangefor5")
    for d in range(1, 6):
        for sample in range(96):
            names = rng.sample(identifiers, d)
            a, z = names[0], names[-1]
            c = sample + 1
            forms = (
                f"{a}--{c}*{z}", f"({a}+-{c})*({z}-offset2)",
                f"-{c}*({z}-(offset2*{a}))", f"{c}-{z}-{a}+{a}*0",
                f"({c}+{a})*({a}+{z}*({a}-1))", f"({z})*{c}*-2*{a}",
                f"offset2-({a}-({z}-{c}))", f"0*({a}+{z})-{c}",
                f"({a}-{a})*({z}+-{c})", f"{z}*({a}*{c})",
                f"({a}--1)*(-{c}*offset2)+{z}", f"(({c}))",
            )
            formula = forms[sample % len(forms)]
            params = {}
            if "offset2" in formula:
                params["offset2"] = rng.choice((-1000000, -13, 0, 1, 1000000))

            def gap():
                return " " * rng.randrange(3)

            def space():
                return " " * rng.randint(1, 4)

            def arrange(text):
                # Preserve unary minus immediately adjacent to its integer.
                return "".join(gap() + ch + gap() if ch in "+*()" else ch for ch in text)

            if sample % 3:
                params["sumfor"] = rng.choice((0, 1, 37, 10**15))
                first = "sumfor"
            else:
                first = str(sample)
            text = gap() + "sum" + gap() + "(" + gap() + arrange(formula)
            if d > 1:
                params["inside2"] = rng.randrange(5)
            for i, name in enumerate(names):
                if i == 0:
                    bound = first
                else:
                    terms = ["inside2", str(i), names[0], "7*" + names[0]]
                    if i > 1:
                        terms.extend(("2*" + names[1], names[i - 1]))
                    rng.shuffle(terms)
                    bound = "+".join(terms)
                text += space() + "for" + space() + name + space() + "in" + space()
                text += "range" + gap() + "(" + gap() + arrange(bound) + gap() + ")"
            yield text + gap() + ")" + gap(), params


def check():
    texts = set()
    for source, params in patterns():
        compare(source, params)
        texts.add(source)
    assert len(texts) == 480
    compare("sum((i-j+1)*c for i in range(n) for j in range(i + 1))",
            {"c": -3, "n": 10**12})
    compare("sum((A + b) * (C - d) for A in range(14 + bias) for b in range( A ))",
            {"C": 15, "d": -1, "bias": -14})
    compare("sum(((a)-(b*c)+(a*(b-c))) for a in range(3) for b in range(a)"
            " for c in range(8*a+b+3))", {})
    wrapped = "(" * 90 + "-0" + ")" * 90
    compare(("sum(" + wrapped + " for Q in range(1))").ljust(800), {})
    compare("  sum ( -1000000  for  x  in  range (1000000000000000) )  ", {})
    compare("sum (before for before in range(0))", {})
    compare("sum (9 for i in range (n) for j in range(i))", {"n": 1})
    compare("sum(a--1- -2*-3+(-4) for a in range(q+p))", {"q": 9, "p": 3})
    compare("sum(sumfor for in2 in range(1) for for2 in range(3*in2))", {"sumfor": -2})
    compare("sum(i*j*k*l*m for i in range(1) for j in range(1) for k in range(1) "
            "for l in range(1) for m in range(i+j+k+l))", {})
    compare("sum(" + "i-" * 23 + "0 for i in range(2))", {})
    balanced = "zero"
    for _ in range(5):
        balanced = "(" + balanced + "+" + balanced + ")"
    compare("sum(" + balanced + " for i in range(1))", {"zero": 0})


if __name__ == "__main__":
    check()
