"""Compare the reader with Python syntax trees and numerical bound probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    assert isinstance(node, ast.BinOp)
    a, b = bound(node.left, env), bound(node.right, env)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def expression(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    symbol = {ast.Mult: "*", ast.Sub: "-", ast.Add: "+"}[type(node.op)]
    return symbol, expression(node.left, env), expression(node.right, env)


def reference(source, params):
    call = ast.parse(source.strip(), mode="eval").body
    assert call.func.id == "sum"
    gen, = call.args
    rows = []
    zero = params.copy()
    names = []
    for clause in gen.generators:
        assert clause.iter.func.id == "range"
        stop, = clause.iter.args
        offset = bound(stop, zero)
        # An affine stop is fixed by its value at zero and on each basis vector.
        coefficients = tuple(bound(stop, zero | {key: 1}) - offset for key in names)
        assert 0 <= offset <= 10**15 and all(0 <= k <= 8 for k in coefficients)
        rows.append((offset,) + coefficients)
        names.append(clause.target.id)
        zero[clause.target.id] = 0
    env = params | {name: ("var", i) for i, name in enumerate(names)}
    return tuple(rows), expression(gen.elt, env)


def exact(actual, wanted):
    if type(actual) is not type(wanted):
        return False
    if type(wanted) is tuple:
        return len(actual) == len(wanted) and all(exact(a, b) for a, b in zip(actual, wanted))
    return actual == wanted


def verify(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    original = params.copy()
    expected = reference(source, params)
    actual = read(source, params)
    assert params == original
    assert exact(actual, expected), (source, params, actual, expected)


def generated(rng, index):
    names = ("forIn", "in_for", "range9", "sum_range", "forIn2")[:1 + index % 5]
    params = {"forIncome": -rng.randint(1, 1_000_000)}

    def pad():
        return rng.choice(("", "", " ", "  "))

    def gap():
        return rng.choice((" ", "  ", "   "))

    # At most five index leaves, so even an all-product tree fits the degree limit.
    parts = list(names) + ["forIncome", "-1000000", "0", str(rng.randrange(1001))]
    rng.shuffle(parts)
    while len(parts) > 1:
        k = rng.randrange(len(parts) - 1)
        combined = parts[k] + pad() + rng.choice("+-*") + pad() + parts[k+1]
        if rng.randrange(3):
            combined = "(" + pad() + combined + pad() + ")"
        parts[k:k+2] = [combined]
    text = pad() + "sum" + pad() + "(" + pad() + parts[0]
    for i, name in enumerate(names):
        if i == 0:
            if index % 3 == 0:
                terms = ["0" if index % 2 else "1000000000000000"]
            else:
                params["rangeSize"] = rng.randrange(10**15 + 1)
                terms = ["rangeSize"]
        else:
            terms = []
            for previous in names[:i]:
                if rng.randrange(2):
                    terms.append(str(rng.randint(1, 7)) + pad() + "*" + pad() + previous)
                terms.append(previous)
            if rng.randrange(2):
                params["min_offset"] = 11
                terms.extend(("min_offset", "5"))
            rng.shuffle(terms)
        stop = (pad() + "+" + pad()).join(terms)
        text += (gap() + "for" + gap() + name + gap() + "in" + gap() +
                 "range" + pad() + "(" + pad() + stop + pad() + ")")
    return text + pad() + ")" + pad(), params


def main():
    samples = (
        ("sum(-0 for i in range(0))", {}),
        ("  sum ( ( ( -1000000 ) )   for   format_2   in   range (  1 ) )  ", {}),
        ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}),
        ("sum(i--2*-3-4-i for i in range(1))", {}),
        ("sum(0*(a-(b-c))*(a*b) for a in range(8) for b in range(a) for c in range(8*a+b))", {}),
        ("sum(1-2-3-4+5*6*7 for item in range(big+small+4))", {"big": 10**12, "small": 11}),
        ("sum((x)*((x))*-1 for x in range(cap))", {"cap": 0}),
        ("sum(v+vary for v in range(k) for vary in range(3*v + 2 + 5*v + k))",
         {"k": 5}),
        ("sum(" + "(" * 20 + "z" + ")" * 20 + " for z in range(1))", {}),
        ("sum(0 - (a-0) * (0-0) for a in range(7))".ljust(800), {}),
    )
    for source, params in samples:
        verify(source, params)
    rng = Random(2143)
    for index in range(400):
        verify(*generated(rng, index))
    print(f"Passed {400 + len(samples)} exact comparisons across one to five loops.")


if __name__ == "__main__":
    main()
