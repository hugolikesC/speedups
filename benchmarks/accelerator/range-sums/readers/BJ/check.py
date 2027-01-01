"""Differential checks against Python syntax trees and numeric bound probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound_value(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    assert isinstance(node, ast.BinOp)
    a = bound_value(node.left, env)
    b = bound_value(node.right, env)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def expression(node, names, params):
    if isinstance(node, ast.Name):
        if node.id in params:
            return params[node.id]
        return ("var", names.index(node.id))
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return (op, expression(node.left, names, params), expression(node.right, names, params))


def reference(source, params):
    call = ast.parse(source.strip()).body[0].value
    assert call.func.id == "sum"
    (generator,) = call.args
    rows, names = [], []
    values = params.copy()
    for clause in generator.generators:
        assert clause.iter.func.id == "range"
        (stop,) = clause.iter.args
        offset = bound_value(stop, values)
        row = [offset]
        for name in names:
            values[name] = 1
            row.append(bound_value(stop, values) - offset)
            values[name] = 0
        assert 0 <= offset <= 10**15 and all(0 <= c <= 8 for c in row[1:])
        rows.append(tuple(row))
        name = clause.target.id
        assert name not in values
        values[name] = 0
        names.append(name)
    return tuple(rows), expression(generator.elt, names, params)


def assert_plain(node):
    if type(node) is tuple:
        for child in node:
            assert_plain(child)
    else:
        assert type(node) in (int, str)


def verify(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    frozen = params.copy()
    expected = reference(source, params)
    got = read(source, params)
    assert params == frozen
    assert_plain(got)
    assert got == expected, (source, params, expected, got)


def fixed():
    yield "sum(i for i in range(0))", {}
    yield "sum(0 for a in range(1000000000000000))", {}
    yield "   sum   ( -1000000    for   j   in   range  ( n )   )  ", {"n": 0}
    yield "sum(negative for i in range(zero + 9))", {"negative": -67, "zero": 0}
    yield "sum(((-0)) for i in range(1+2+3))", {}
    yield "sum( ( ( weight ) ) for a in range(1) for b in range(2) for c in range(0))", {"weight": 0}
    yield "sum(((idx)) for idx in range(n) for j in range(n) for k in range(idx))", {"n": 7}
    yield "sum((-3) * (a-1) - (-3) for a in range(17))", {}
    yield "sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}
    yield "sum(0*0*(-2)-0-0+0 for outer in range(1))", {}
    yield "sum(a--3*-2+a*(a+1)*-4 for a in range(100))", {}
    yield "sum(((x-y)*(y-x))-(x-(2-y)) for x in range(5) for y in range(x))", {}
    yield (
        "sum ( before - -1 * for2 + (inside - (range4 + summer))"
        " for before in range (limit) for for2 in range (2*before)"
        " for inside in range (2+before+for2+6*before+before)"
        " for range4 in range (8*inside+for2+size)"
        " for summer in range (range4 + 2 * before + 3 * inside + size + size))",
        {"limit": 10**15, "size": 11},
    )
    yield "sum(" + "a" + "-1" * 23 + " for a in range(1))", {}
    # A balanced expression with 32 leaves and 31 binary operations.
    balanced = "1"
    for _ in range(5):
        balanced = "(" + balanced + "-" + balanced + ")"
    yield "sum(" + balanced + " for a in range(2))", {}
    yield "sum(((a)) for a in range(2))".ljust(800), {}


def random_source(rng, size):
    names = ("i", "inBox", "before_4", "rangeSum", "sumFor_in")[:size]
    available = {
        "n": rng.randrange(10**12 + 1),
        "start": rng.randrange(10**6 + 1),
        "fee": rng.randint(-1_000_000, 1_000_000),
        "inBox2": -1_000_000,
        "zero": 0,
    }
    params = {}

    def spaces(required=0):
        return " " * (required + rng.randrange(3))

    def render(tokens):
        for token in tokens:
            if token in available:
                params[token] = available[token]
        return "".join(token + spaces() for token in tokens)

    budget = 10 - size

    def formula(leaves):
        nonlocal budget
        if leaves == 1:
            if budget and rng.randrange(2):
                budget -= 1
                token = rng.choice(names)
            else:
                token = rng.choice(("0", "1", "1000000", "-37", "-1", "fee", "inBox2", "zero"))
            tokens = [token]
        else:
            split = rng.randrange(1, leaves)
            tokens = formula(split) + [rng.choice("+-*")] + formula(leaves - split)
        if rng.randrange(3) == 0:
            tokens = ["("] + tokens + [")"]
        return tokens

    source = spaces() + "sum" + spaces() + "(" + spaces() + render(formula(rng.randint(1, 9)))
    for i, name in enumerate(names):
        if not i:
            tokens = rng.choice((["n"], ["0"], ["start", "+", "n", "+", "1"]))
        elif rng.randrange(4) == 0:
            tokens = [rng.choice(names[:i] + ("0", "start"))]
        else:
            terms = [["n"], ["start"], ["2"]]
            for old in names[:i]:
                terms.append([str(rng.randint(1, 7)), "*", old])
                if rng.randrange(2):
                    terms.append([old])
            rng.shuffle(terms)
            tokens = terms[0]
            for term in terms[1:]:
                tokens = tokens + ["+"] + term
        source += spaces(1) + "for" + spaces(1) + name + spaces(1) + "in" + spaces(1)
        source += "range" + spaces() + "(" + spaces() + render(tokens) + ")"
    source += spaces() + ")" + spaces()
    if len(source) > 800:
        source = " ".join(source.split())
    return source, params


def main():
    count = 0
    for source, params in fixed():
        verify(source, params)
        count += 1
    rng = Random(6102)
    for size in range(1, 6):
        for _ in range(100):
            verify(*random_source(rng, size))
            count += 1
    print(f"Matched {count} independent tree and bound checks.")


if __name__ == "__main__":
    main()
