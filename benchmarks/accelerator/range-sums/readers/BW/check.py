"""Compare fixed and generated examples with an independent syntax tree walk."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    call = ast.parse(source.strip()).body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    names = []
    bounds = []
    used = set()

    def add_term(node, row):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                add_term(node.left, row)
                add_term(node.right, row)
            else:
                assert isinstance(node.op, ast.Mult)
                assert isinstance(node.left, ast.Constant) and node.left.value > 0
                row[1 + names.index(node.right.id)] += node.left.value
        elif isinstance(node, ast.Constant):
            row[0] += node.value
        elif isinstance(node, ast.Name) and node.id in params:
            used.add(node.id)
            row[0] += params[node.id]
        else:
            assert isinstance(node, ast.Name)
            row[1 + names.index(node.id)] += 1

    def tree(node):
        if isinstance(node, ast.Name):
            if node.id in params:
                used.add(node.id)
                return params[node.id]
            return ("var", names.index(node.id))
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        assert isinstance(node, ast.BinOp)
        symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return (symbol, tree(node.left), tree(node.right))

    assert 1 <= len(gen.generators) <= 5
    for clause in gen.generators:
        assert clause.iter.func.id == "range" and not clause.ifs
        assert clause.target.id not in names and clause.target.id not in params
        stop, = clause.iter.args
        row = [0] * (len(names) + 1)
        add_term(stop, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        bounds.append(tuple(row))
        names.append(clause.target.id)
    result = tuple(bounds), tree(gen.elt)
    assert used == params.keys()
    return result


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(got) is tuple:
        return len(got) == len(expected) and all(exact(x, y) for x, y in zip(got, expected))
    return got == expected


def check(source, params):
    assert len(source) <= 800 and source.isascii() and source.isprintable()
    expected = reference(source, params)
    before = params.copy()
    actual = read(source, params)
    assert params == before
    assert exact(actual, expected), (source, params, actual, expected)


def generated():
    rng = Random(90451)
    pool = ("i", "ii", "i2", "I2", "for_2", "inform", "rangein", "inrange",
            "inrangeinrange", "sum1", "before", "forage", "range_0", "sum_in")
    expressions = (
        "{a} - {b} - {p} - -17",
        "{p} * ( {a} + {b} * ( {a} - {c} ) )",
        "( {a} + -1 ) * ( {b} - -2 ) + {p}",
        "( ( {p} ) )",
        "{a}",
        "-1000000",
        "( {a} + {p} ) * ( {b} + {p} ) * ( {c} - 6 )",
        "{a} * ( {b} * ( {p} * {c} ) )",
        "{p} - {a} * -5 * ( {b} - 3 ) + {c} * 0",
        "( ( {a} - {b} ) - ( {p} - {c} ) )",
        "-9 * {a} * {a} - {p} + ( {b} * -3 )",
        "( {p} + ( {a} - {a} ) ) * ( ( {c} + 1 ) * {b} )",
        "{p} - ( {a} - ( {b} - ( {c} - {p} ) ) )",
    )
    first = ("0", "1000000000000000", "sum_limit", "3 + sum_limit + 1",
             "sum_limit + 0 + sum_limit", "1 + 4 + 7")

    def space(required=0):
        return " " * rng.randint(required, 3)

    def spaced(text):
        return "".join(space() + word for word in text.split()) + space()

    for count in range(1, 6):
        for trial in range(100):
            names = rng.sample(pool, count)
            pattern = expressions[trial % len(expressions)]
            expr = pattern.format(a=names[0], b=names[-1], c=names[count//2], p="factor_in")
            params = {}
            if "{p}" in pattern:
                params["factor_in"] = rng.choice((-1000000, -7, -1, 0, 3, 1000000))
            stops = [first[trial % len(first)]]
            if "sum_limit" in stops[0]:
                params["sum_limit"] = rng.randint(0, 10**14)
            for k in range(1, count):
                a, b = names[0], names[k-1]
                variants = (a, f"8 * {b} + 0", f"1 + {a} + {b} + 2",
                            f"2 * {b} + 3 * {a} + 4 + {a}", "13",
                            f"0 + {b} + 3 * {b} + 4 * {b} + 0",
                            f"{b} + extra + {a} + 2 * {a} + extra")
                stop = variants[(trial + k) % len(variants)]
                if "extra" in stop:
                    params["extra"] = rng.randint(0, 250)
                stops.append(stop)
            source = space() + "sum" + space() + "(" + spaced(expr)
            for name, stop in zip(names, stops):
                source += (space(1) + "for" + space(1) + name + space(1) + "in" +
                           space(1) + "range" + space() + "(" + spaced(stop) + ")")
            yield source + space() + ")" + space(), params


def main():
    fixed = (
        ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"n": 10**12, "c": -3}),
        ("sum(-0--1*-2+0 for j in range(0))", {}),
        ("sum(x-y*z-a*b for x in range(3) for y in range(x) for z in range(2*x+y+5)"
         " for a in range(y+z) for b in range(2*y+z+x+a+2))", {}),
        ("sum(i-i-i*i*i for i in range(0+0+0))", {}),
        ("sum((forinrange+inrange)*sumrange for inrange in range(4)"
         " for forinrange in range(inrange+1))", {"sumrange": 0}),
        ("sum((((((h))))) for h in range(1))".ljust(800), {}),
        ("sum(x+xx*z for x in range(9) for xx in range(x+1)"
         " for z in range(3*x+2*xx+x+xx+4*x+5*xx))", {}),
        ("sum ( ( limit - -4 ) * 0 for i in range( limit + 2 ) )", {"limit": 73}),
        ("sum(0*0+0-0 for s in range(0) for t in range(1*s+0))", {}),
        ("  sum   (  -1000000   for    before   in   range   (  big  )   )  ",
         {"big": 10**15}),
        ("sum(i*i*i*i*i*i*i*i*i for i in range(1000000000000000))", {}),
        ("sum(1-2-3-4-5-6-7-8-9-10-11-12-13-14-15-16-17-18-19-20-21"
         " for token in range(0))", {}),
        ("sum((i*ii+iii)*-3 for i in range(limit) for ii in range(i+limit)"
         " for iii in range(limit+2*i+limit+3*ii))", {"limit": 500000000000000}),
        ("sum((price-count)*-5 for count in range(quantity))",
         {"price": 0, "quantity": 10**15}),
        ("sum((price-count)*-5 for count in range(quantity))",
         {"price": -1000000, "quantity": 0}),
    )
    for source, params in fixed:
        check(source, params)
    for source, params in generated():
        check(source, params)
    print("500 generated comparisons and", len(fixed), "fixed cases passed")


if __name__ == "__main__":
    main()
