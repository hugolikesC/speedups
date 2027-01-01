"""Compare the local reader with syntax trees and affine basis probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound_value(node, environment):
    if isinstance(node, ast.Name):
        return environment[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    assert isinstance(node, ast.BinOp)
    a = bound_value(node.left, environment)
    b = bound_value(node.right, environment)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def tree(node, indices, params):
    if isinstance(node, ast.Name):
        if node.id in params:
            return params[node.id]
        return "var", indices.index(node.id)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return op, tree(node.left, indices, params), tree(node.right, indices, params)


def reference(source, params):
    outer = ast.parse(source.strip(), mode="eval").body
    assert outer.func.id == "sum"
    gen, = outer.args
    indices = []
    rows = []
    for loop in gen.generators:
        assert loop.iter.func.id == "range"
        stop, = loop.iter.args
        values = params.copy()
        values.update(dict.fromkeys(indices, 0))
        offset = bound_value(stop, values)
        row = [offset]
        for name in indices:
            values[name] = 1
            row.append(bound_value(stop, values) - offset)
            values[name] = 0
        assert 0 <= offset <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(tuple(row))
        indices.append(loop.target.id)
    used = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert used - set(indices) - {"range"} == set(params)
    return tuple(rows), tree(gen.elt, indices, params)


def exact_types(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        for a, b in zip(actual, expected, strict=True):
            exact_types(a, b)


def check(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    expected = reference(source, params)
    before = params.copy()
    actual = read(source, params)
    assert before == params
    assert actual == expected, (source, params, actual, expected)
    exact_types(actual, expected)


def spaced(tokens, rng, layout):
    pieces = []
    previous = None
    for token in tokens:
        required = token in ("for", "in") or previous in ("for", "in")
        extra = 0 if layout == 0 else 2 if layout == 1 else rng.randrange(3)
        pieces.append(" " * (int(required) + extra))
        pieces.append(token)
        previous = token
    return "".join(pieces) + " " * layout


def generated(rng, size, trial):
    families = (
        ("i", "i1", "i11", "I1", "i_1"),
        ("forin", "inrange", "sum_for", "inner", "rangeIndex"),
        ("x", "y", "z", "U", "V"),
        ("before", "inform", "sum1", "range2", "infoRange"),
    )
    names = families[trial % 4][:size]
    x, y = names[0], names[-1]
    p = "sumforin"
    bodies = (
        (x, "-", y, "-", p, "-", "-7"),
        ("(", x, "+", "-2", ")", "*", "(", y, "-", p, ")"),
        ("-1000000", "*", "(", p, "-", "(", x, "+", y, ")", ")"),
        (p, "*", "(", x, "*", y, ")", "*", "-3", "+", "-0"),
        ("(", "(", "(", p, ")", ")", ")"),
        ("0", "-", "(", "-1", "-", x, ")", "+", p, "*", "0"),
        ("(", p, "+", x, ")", "*", "-1", "*", "(", y, "-", "-4", ")"),
        ("-5", "+", p, "-", "(", "(", x, ")", "-", "(", y, "-", "2", ")", ")"),
        (p, "+", x, "*", "-6", "*", y, "-", "-2", "*", x),
        ("(", x, "+", "1", ")", "*", "(", y, "-", "1", ")", "+", p),
        (p, "*", "0", "-", "0", "*", "-2", "+", "0"),
    )
    tokens = ["sum", "(", *bodies[trial % len(bodies)]]
    params = {p: (-1000000, -7, 0, 5, 1000000)[trial % 5]}
    for j, name in enumerate(names):
        if not j:
            terms = rng.choice([
                [("0",)], [("1000000000000000",)], [("inCount",)],
                [("base",), ("19",), ("base",), ("inCount",)],
            ])
        else:
            prev = names[j-1]
            terms = [(prev,)] if j == 1 else [(prev,), (names[j-2],)]
            if trial % 7:
                terms += [(str(rng.randint(1, 7)), "*", prev), ("base",), ("2",)]
            if j >= 3 and trial % 2:
                terms += [("3", "*", names[0]), ("base",), ("inCount",)]
            if trial % 13 == 0:
                terms = [("8", "*", prev)]
        rng.shuffle(terms)
        tokens.extend(("for", name, "in", "range", "("))
        for pos, term in enumerate(terms):
            if pos:
                tokens.append("+")
            tokens.extend(term)
        tokens.append(")")
    tokens.append(")")
    if "inCount" in tokens:
        params["inCount"] = 400000000000000
    if "base" in tokens:
        params["base"] = rng.randrange(1000000)
    return spaced(tokens, rng, trial % 3), params


def main():
    manual = (
        ("sum((i-j+1)*c for i in range(n) for j in range(i+1))", {"c": -3, "n": 10**12}),
        ("sum(0 for a in range(0))", {}),
        ("sum(-0 for forinrange in range(0))", {}),
        ("sum(((-1000000)) for inin in range(1000000000000000))", {}),
        ("sum(v*v*v*v*v*v*v*v*v for v in range(9))", {}),
        ("sum(-2*-3--4*-5+6 for offset in range(3))", {}),
        (" sum ( a*(b*(c-d))-(a-b)*(c+d) for a in range (1) for b in range(a)"
         " for c in range(2*b+a+7*a+6*b) for d in range(a+c+b) ) ", {}),
        ("sum(" + "(" * 18 + "value" + ")" * 18 + " for n in range(value))", {"value": 0}),
        ("sum(i+zero for i in range(n))".ljust(800), {"zero": 0, "n": 10**15}),
        ("sum (  sumrange * -1   for  inputA    in   range ( n+n+3 )    "
         "for    inputAB in  range  ( inputA + 7 * inputA )  )", {"sumrange": -4, "n": 6}),
    )
    for source, params in manual:
        check(source, params)
    rng = Random(6137)
    for size in range(1, 6):
        for trial in range(88):
            check(*generated(rng, size, trial))
    print(f"Verified {len(manual) + 5 * 88} inputs across one through five loops")


if __name__ == "__main__":
    main()
