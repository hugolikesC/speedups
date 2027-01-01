"""Check the reader against Python syntax and independent affine samples."""

import ast
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def scalar(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    a, b = scalar(node.left, env), scalar(node.right, env)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def tree(node, params, names):
    if isinstance(node, ast.Name):
        if node.id in names:
            return ("var", names.index(node.id))
        return params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    sign = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return (sign, tree(node.left, params, names), tree(node.right, params, names))


def reference(source, params):
    gen = ast.parse(source.strip()).body[0].value.args[0]
    names = []
    rows = []
    env = params.copy()
    for clause in gen.generators:
        stop = clause.iter.args[0]
        # An affine function at the origin gives its offset. Each unit
        # vector then changes the result by the corresponding coefficient.
        base = scalar(stop, env)
        row = [base]
        for name in names:
            env[name] = 1
            row.append(scalar(stop, env) - base)
            env[name] = 0
        assert 0 <= base <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        rows.append(tuple(row))
        names.append(clause.target.id)
        env[clause.target.id] = 0
    used = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert used - set(names) - {"range"} == set(params)
    return tuple(rows), tree(gen.elt, params, names)


def exact(actual, expected):
    assert type(actual) is type(expected), (actual, expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for child, goal in zip(actual, expected):
            exact(child, goal)
    else:
        assert actual == expected, (actual, expected)


def examples():
    names = ("begin", "begin2", "forage", "rangeMark", "sum_before")
    for depth in range(1, 6):
        x, y = names[0], names[depth - 1]
        for layout in range(8):
            gap = " " * (layout % 3)
            sep = " " * (1 + layout // 3)
            first = ("0", "limit_for", "1000000000000000", "pad_in+1+pad_in",
                     "35", "1", "limit_for+0", "0+pad_in")[layout]
            stops = [first]
            for i in range(1, depth):
                if layout == 0:
                    terms = [names[i - 1]]
                elif layout == 1:
                    terms = ["8*" + names[0]]
                elif layout == 2:
                    terms = ["pad_in", "11", "0"]
                else:
                    terms = ["pad_in", "1", "2*" + names[0], names[0]]
                    for earlier in names[1:i]:
                        terms += [earlier, "7*" + earlier]
                    if layout % 2:
                        terms.reverse()
                stops.append("+".join(terms))
            suffix = ""
            for name, stop in zip(names, stops):
                stop = stop.replace("+", gap + "+" + gap).replace("*", "*" + gap)
                suffix += (sep + "for " + gap + name + sep + "in " + gap
                           + "range" + gap + "(" + gap + stop + gap + ")")
            for expr in (
                "0", "(-1000000)", "((begin))", "rate", "-0--0",
                f"{x}-{y}-3+4-5", f"{x}-({y}-({x}--7))",
                f"{x}*-2-({y}+(rate--7))*-3", f"(({x} + {y}) * ({y} - 2)) * ({x}-(rate-(-4)))",
                f"{y}*{x}*{y}*{x}*{y}", f"({x}-1)*({y}+1)+0*({y}-{x})",
                f"( {y} - -1 ) * ( rate + 1000000 ) + ( ( {x} ) )",
            ):
                source = gap + "sum" + gap + "(" + gap + expr + suffix + gap + ")" + gap
                options = {"limit_for": 10**15, "pad_in": 31,
                           "rate": (-1000000, -17, 0, 1000000)[layout % 4]}
                yield source, {key: val for key, val in options.items() if key in source}

    # All three-operator sequences, both ungrouped and in all five tree shapes.
    for a, b, c in product("+-*", repeat=3):
        for expr in (
            f"i{a}-2{b}j{c}k", f"((i{a}-2){b}j){c}k", f"(i{a}(-2{b}j)){c}k",
            f"(i{a}-2){b}(j{c}k)", f"i{a}((-2{b}j){c}k)", f"i{a}(-2{b}(j{c}k))",
        ):
            yield f"sum({expr} for i in range(3) for j in range(i) for k in range(i+j))", {}

    yield "sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}
    yield "sum(2*i+-3 for i in range( 7 ))".ljust(800), {}
    yield "sum(" + "+".join(["(x+1+2+3+4+5+6+7)"] * 4) + " for x in range(0))", {}
    yield "sum(a" + "-1" * 23 + " for a in range(1))", {}
    yield "sum(in2*in2_+in2__ for in2 in range(7) for in2_ in range(in2))", {"in2__": 9}
    yield "sum(sum1*range1 for sum1 in range(9) for range1 in range(1*sum1+7*sum1))", {}
    yield "sum( k - (m - -9)*q for k in range(negative+9) for m in range(k+q))", {"negative": -7, "q": 0}


if __name__ == "__main__":
    seen = set()
    for source, params in examples():
        assert source.isascii() and source.isprintable() and len(source) <= 800
        before = params.copy()
        expected = reference(source, params)
        actual = read(source, params)
        assert params == before
        exact(actual, expected)
        seen.add(source)
    assert len(seen) >= 330
    print("Checked", len(seen), "distinct expressions")
