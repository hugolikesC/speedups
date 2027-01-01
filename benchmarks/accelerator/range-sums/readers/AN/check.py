"""Compare the token reader with independent trees from Python syntax."""

import ast
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    generator = ast.parse(source.strip(), mode="eval").body.args[0]
    indices = []
    bounds = []

    def stop(node):
        if isinstance(node, ast.BinOp):
            lhs, rhs = stop(node.left), stop(node.right)
            if isinstance(node.op, ast.Add):
                return tuple(x + y for x, y in zip(lhs, rhs))
            assert isinstance(node.op, ast.Mult) and not any(lhs[1:])
            return tuple(lhs[0] * x for x in rhs)
        if isinstance(node, ast.Name) and node.id in indices:
            return (0,) + tuple(int(name == node.id) for name in indices)
        number = node.value if isinstance(node, ast.Constant) else params[node.id]
        return (number,) + (0,) * len(indices)

    for clause in generator.generators:
        row = stop(clause.iter.args[0])
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        bounds.append(row)
        indices.append(clause.target.id)

    def expression(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return ("var", indices.index(node.id))
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        sign = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return (sign, expression(node.left), expression(node.right))

    return tuple(bounds), expression(generator.elt)


def compare(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    before = params.copy()
    expected = reference(source, params)
    actual = read(source, params)
    assert params == before
    assert actual == expected, (source, params, actual, expected)

    def exact_types(a, b):
        assert type(a) is type(b)
        if type(a) is tuple:
            for x, y in zip(a, b):
                exact_types(x, y)

    exact_types(actual, expected)


def generated(rng, depth):
    names = ("inform", "inform1", "range_in", "sum2", "forRange")[:depth]
    params = {
        "range_in2": rng.randrange(10**15 - 20),
        "informed": rng.randint(-1_000_000, 1_000_000),
    }

    def space():
        return " " * rng.randrange(3)

    def binary(a, op, b):
        return a + space() + op + space() + b

    def group(text):
        return "(" + space() + text + space() + ")"

    def atom():
        token = rng.choice(names + ("-1", "0", "12", "-1000000", "informed"))
        return group(token) if rng.randrange(3) == 0 else token

    body = "informed"
    for _ in range(rng.randint(1, 4)):
        term = atom()
        for _ in range(rng.randrange(3)):
            term = binary(term, "*", atom())
        if rng.randrange(2):
            term = group(binary(term, rng.choice(("+", "-")), atom()))
        body = binary(body, rng.choice(("+", "-")), term)
    if rng.randrange(2):
        body = group(body)

    for i, name in enumerate(names):
        if not i:
            terms = ["range_in2", str(rng.randint(0, 19))]
        else:
            terms = [binary(str(rng.randint(1, 7)), "*", names[i - 1]), names[i - 1]]
            if i >= 2:
                terms.append(names[i - 2])
            terms.append(str(rng.randint(0, 9)))
        rng.shuffle(terms)
        bound = (space() + "+" + space()).join(terms)
        body += space() + " for " + space() + name + space() + " in " + space()
        body += "range" + space() + group(bound)
    return space() + "sum" + space() + group(body) + space(), params


def main():
    compare("sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12})
    compare("sum(0 for i in range(0))", {})
    compare("sum(((-0)) for in1 in range(1000000000000000))", {})
    compare("sum(x*-2--1*x+-3 for x in range(3))", {})
    compare("sum(1-2-3-4+5*6*7 for f in range(24))", {})
    compare("sum((x-(x-1))*(2*(x*-3)) for x in range(7))", {})
    compare("sum(i*i*i*i*i*i*i*i*i for i in range(2))", {})
    compare("sum(0*(i-i)+0*i--0 for i in range(n + 2 + n))", {"n": 23})
    compare("sum(INT for FOR in range(N))", {"N": 0, "INT": -1_000_000})
    compare("sum(i for i in range(1) for j in range(i) for k in range(j + i))", {})
    compare(
        "sum(e*(d-(c-(b-a))) for a in range(n) for b in range(a) for c in range(b)"
        " for d in range(c) for e in range(a+4*d+7*a+2+b+4*d+8*c+v+2*b))",
        {"n": 10**15, "v": 10**15 - 2},
    )
    name = "before_range_in_summary" * 15
    compare("sum(" + name + " for " + name + " in range ( 8 ))", {})
    compare(
        " sum  (  -2 * (sum1 - -1)   for  sum1  in  range (in1)  "
        "for  for1  in  range( 5 * sum1 + 3*sum1 ) for range1 in range (for1+sum1+in1) )  ",
        {"in1": 32},
    )
    deep = "i"
    for _ in range(23):
        deep = "1-(" + deep + ")"
    compare("sum(" + deep + " for i in range(0))", {})
    wide = "i"
    for _ in range(5):
        wide = "(" + wide + "+" + wide + ")"
    compare(("sum(" + wide + " for i in range(1))").ljust(800), {})
    rng = Random(1643)
    for depth in range(1, 6):
        for _ in range(80):
            compare(*generated(rng, depth))


if __name__ == "__main__":
    main()
