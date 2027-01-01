"""Numeric probes for stop coefficients and a syntax-tree oracle for the body."""

import ast
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def stop_value(node, point):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return point[node.id]
    assert isinstance(node, ast.BinOp)
    a, b = stop_value(node.left, point), stop_value(node.right, point)
    if isinstance(node.op, ast.Mult):
        return a * b
    assert isinstance(node.op, ast.Add)
    return a + b


def reference(source, params):
    root = ast.parse(source.strip(), mode="eval").body
    assert root.func.id == "sum" and len(root.args) == 1
    gen = root.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    names = []
    bounds = []
    zero = params.copy()
    for loop in gen.generators:
        assert loop.iter.func.id == "range" and not loop.ifs
        stop, = loop.iter.args
        offset = stop_value(stop, zero)
        assert 0 <= offset <= 10**15
        coefficients = tuple(stop_value(stop, zero | {name: 1}) - offset for name in names)
        assert all(0 <= x <= 8 for x in coefficients)
        bounds.append((offset,) + coefficients)
        name = loop.target.id
        assert name not in zero
        names.append(name)
        zero[name] = 0

    def expression(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return "var", names.index(node.id)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        assert isinstance(node, ast.BinOp)
        symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return symbol, expression(node.left), expression(node.right)

    return tuple(bounds), expression(gen.elt)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, e in zip(actual, expected):
            exact(a, e)
    else:
        assert actual == expected


def shape(tree):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 1, 1, 0
    if tree[0] == "var":
        return 1, 1, 1
    a, b, c = shape(tree[1])
    x, y, z = shape(tree[2])
    return a + x + 1, max(b, y) + 1, c + z if tree[0] == "*" else max(c, z)


def check(source, params):
    assert len(source) <= 800 and source.isascii() and source.isprintable()
    expected = reference(source, params)
    count, depth, degree = shape(expected[1])
    assert count <= 63 and depth <= 24 and degree + len(expected[0]) <= 10
    saved = params.copy()
    result = read(source, params)
    assert params == saved and result == expected, (source, params, result, expected)
    exact(result, expected)


def example(rng, d):
    pool = ("inBox", "for2", "rangex", "sum3", "x", "x1", "x10", "a_b", "A", "before")
    names = rng.sample(pool, d)
    params = {}
    available = 5

    def gap(minimum=0):
        return " " * (minimum + rng.randrange(3))

    def joined(a, op, b):
        return a + gap() + op + gap() + b

    def expr(level):
        nonlocal available
        if level and rng.randrange(5):
            text = joined(expr(level - 1), rng.choice("+-*"), expr(level - 1))
        else:
            kind = rng.randrange(4)
            if kind < 2 and available:
                available -= 1
                text = rng.choice(names)
            elif kind == 2:
                text = rng.choice(("sumfee", "inline", "before1"))
                params.setdefault(text, rng.randint(-1000000, 1000000))
            else:
                text = str(rng.choice((-1000000, -1, 0, 1, 1000000, rng.randint(-50, 50))))
        if rng.randrange(2):
            text = "(" + gap() + text + gap() + ")"
        return text

    source = gap() + "sum" + gap() + "(" + gap() + expr(rng.randrange(5))
    for i, name in enumerate(names):
        parts = []
        if i == 0 or rng.randrange(2):
            if rng.randrange(2):
                params.setdefault("rangeSize", rng.randrange(10**12 + 1))
                parts.append("rangeSize")
            else:
                parts.append(str(rng.choice((0, 1, 17, 10**12))))
        if i:
            earlier = rng.sample(names[:i], min(2, i))
            for token in earlier:
                factor = rng.randint(1, 7)
                parts.append(token if factor == 1 else joined(str(factor), "*", token))
                if rng.randrange(3) == 0:
                    parts.append(token)
        if rng.randrange(3) == 0:
            params.setdefault("in_margin", rng.randrange(80))
            parts.extend(("in_margin", "1"))
        rng.shuffle(parts)
        stop = (gap() + "+" + gap()).join(parts)
        source += (gap(1) + "for" + gap(1) + name + gap(1) + "in" + gap(1) +
                   "range" + gap() + "(" + gap() + stop + gap() + ")")
    return source + gap() + ")" + gap(), params


def main():
    check("sum(-0 for x in range(0))", {})
    check("sum(0*-2-0--4+0*0 for x in range(1000000000000000))", {})
    check(" sum  (  ((inX - -2) * (forY--3) * (-1))  for  inX  in  range ( before ) "
          "for forY in range(1 + 3*inX + inX + 4 * inX) )  ", {"before": 77})
    check("sum(i-j-k+j*k*i - (i-(j-k)) for i in range(x) for j in range(i) "
          "for k in range(j+2*i+1))", {"x": 10**12})
    check("sum((i*j)*(k*l)*m for i in range(9) for j in range(i+1) for k in range(j+i)"
          " for l in range(i+2*j+k) for m in range(l+k+7*j+8*i+j+1))", {})
    check("sum(((fee)) for rate in range(1))".ljust(800), {"fee": -1000000})
    tree = "0"
    for _ in range(23):
        tree = "(" + tree + "-1)"
    check("sum(" + tree + " for ix in range(3))", {})
    tree = "v"
    for _ in range(5):
        tree = "(" + tree + "-" + tree + ")"
    check("sum(" + tree + " for ix in range(1))", {"v": 0})

    rng = Random(71387)
    seen = set()
    for d in range(1, 6):
        for _ in range(100):
            source, params = example(rng, d)
            check(source, params)
            seen.add(source)
    assert len(seen) >= 330
    print("Passed eight boundary examples and", len(seen), "distinct generated sources.")


if __name__ == "__main__":
    main()
