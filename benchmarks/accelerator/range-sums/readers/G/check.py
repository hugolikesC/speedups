"""Differential checks using Python syntax trees and numeric bound probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def stop_value(node, values):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return values[node.id]
    left = stop_value(node.left, values)
    right = stop_value(node.right, values)
    if isinstance(node.op, ast.Add):
        return left + right
    assert isinstance(node.op, ast.Mult)
    return left * right


def reference(source, params):
    call = ast.parse(source.strip()).body[0].value
    assert call.func.id == "sum"
    generator = call.args[0]
    indices = []
    rows = []
    for loop in generator.generators:
        assert loop.iter.func.id == "range"
        stop, = loop.iter.args
        zero = dict(params, **dict.fromkeys(indices, 0))
        origin = stop_value(stop, zero)
        coefficients = tuple(
            stop_value(stop, {**zero, name: 1}) - origin for name in indices
        )
        assert 0 <= origin <= 10**15 and all(0 <= c <= 8 for c in coefficients)
        rows.append((origin,) + coefficients)
        indices.append(loop.target.id)

    symbols = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def tree(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return "var", indices.index(node.id)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        return symbols[type(node.op)], tree(node.left), tree(node.right)

    return tuple(rows), tree(generator.elt)


def same(actual, wanted):
    assert type(actual) is type(wanted), (actual, wanted)
    if isinstance(wanted, tuple):
        assert len(actual) == len(wanted)
        for value, ref in zip(actual, wanted):
            same(value, ref)
    else:
        assert actual == wanted, (actual, wanted)


def verify(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    saved = params.copy()
    want = reference(source, params)
    got = read(source, params)
    assert params == saved
    assert got == want, (source, params, got, want)
    same(got, want)


def varied(rng, size, trial):
    names = rng.sample(("for2", "in_1", "inner", "range4", "sumX", "before"), size)
    params = {"inform": rng.randint(-10**6, 10**6), "sumX2": -trial}

    def space():
        return " " * rng.randrange(3)

    def combine(left, op, right):
        return left + space() + op + space() + right

    # At most five index leaves, whatever grouping the joins generate.
    leaves = [rng.choice(names) for _ in range(1 + trial % 5)]
    leaves.extend(("inform", "sumX2", "-" + str(rng.randrange(1000001)), "0"))
    rng.shuffle(leaves)
    while len(leaves) > 1:
        i = rng.randrange(len(leaves) - 1)
        joined = combine(leaves[i], rng.choice("+-*"), leaves[i + 1])
        if rng.randrange(2):
            joined = "(" + space() + joined + space() + ")"
        leaves[i:i + 2] = [joined]
    source = space() + "sum" + space() + "(" + space() + leaves[0]

    for i, name in enumerate(names):
        terms = []
        if i == 0 or rng.randrange(2):
            if rng.randrange(2):
                params["rangeN"] = 10**12 + trial
                terms.append("rangeN")
            else:
                terms.append(str(trial))
        if rng.randrange(2):
            terms.append(str(rng.randrange(20)))
        for old in names[:i]:
            weight = rng.randint(1, 8)
            if weight > 1 and rng.randrange(2):
                terms.append(old)
                weight -= 1
            terms.append(old if weight == 1 else combine(str(weight), "*", old))
        rng.shuffle(terms)
        stop = (space() + "+" + space()).join(terms)
        source += (space() + " for " + space() + name + space() + " in " + space()
                   + "range" + space() + "(" + space() + stop + space() + ")")
    return source + space() + ")" + space(), params


def main():
    fixed = (
        ("sum(0 for i in range(0))", {}),
        ("sum(-1000000 for j in range(1000000000000000))", {}),
        ("sum((a) for a in range(n))".ljust(800), {"n": 1}),
        ("sum(0*0*-2+0-0-0 for x in range(1))", {}),
        ("sum(0-(i--3)*-4-i-i for i in range(cap))", {"cap": 0}),
        ("sum(c for index in range(c))", {"c": 1000000}),
        ("  sum  ( ( ( before ) )  for   before  in   range ( limit + 1 ) )  ",
         {"limit": 10**15 - 1}),
        ("sum(((a-b)-c)*(a-(b-c)) for a in range(123) for b in range(a)"
         " for c in range(4*b+a+4*b+7*a+1+pad))", {"pad": 3}),
        ("sum(i--2*-3-(j-(-0)) for i in range(n) for j in range(8*i+1))",
         {"n": 10**12}),
        ("sum(i-j*k*t*z for i in range(3) for j in range(i) for k in range(i+j)"
         " for t in range(k+j+i) for z in range(t+2*i+3*k+1+j))", {}),
    )
    for source, params in fixed:
        verify(source, params)
    rng = Random(61073)
    for size in range(1, 6):
        for trial in range(80):
            verify(*varied(rng, size, trial))
    print(f"Matched the independent reader on {len(fixed) + 400} inputs.")


if __name__ == "__main__":
    main()
