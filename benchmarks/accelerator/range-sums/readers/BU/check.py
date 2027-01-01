"""Compare with a restricted syntax walk and independent bound samples."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound(node, inputs):
    if isinstance(node, ast.Name):
        return inputs[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and node.value >= 0
        return node.value
    assert isinstance(node, ast.BinOp)
    a, b = bound(node.left, inputs), bound(node.right, inputs)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def tree(node, names, params):
    if isinstance(node, ast.Name):
        if node.id in params:
            assert abs(params[node.id]) <= 1000000
            return params[node.id], 0
        return ("var", names.index(node.id)), 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return node.value, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        number, _ = tree(node.operand, names, params)
        return -number, 0
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, a = tree(node.left, names, params)
    right, b = tree(node.right, names, params)
    return (op, left, right), (a + b if op == "*" else max(a, b))


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def reference(source, params):
    statement, = ast.parse(source.strip()).body
    call = statement.value
    assert call.func.id == "sum"
    generator, = call.args
    names = []
    rows = []
    inputs = params.copy()
    for loop in generator.generators:
        assert loop.iter.func.id == "range" and not loop.ifs
        stop, = loop.iter.args
        # The value at zero is the offset. Changing just one prior
        # coordinate to one reveals that coordinate's coefficient.
        offset = bound(stop, inputs)
        row = [offset]
        for name in names:
            inputs[name] = 1
            row.append(bound(stop, inputs) - offset)
            inputs[name] = 0
        assert 0 <= offset <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(tuple(row))
        index = loop.target.id
        assert index not in inputs
        names.append(index)
        inputs[index] = 0
    used = {n.id for n in ast.walk(generator) if isinstance(n, ast.Name)}
    assert used - set(names) - {"range"} == set(params)
    assert len(list(ast.walk(generator.elt))) <= 63 and depth(generator.elt) <= 24
    expr, degree = tree(generator.elt, names, params)
    assert 1 <= len(rows) <= 5 and degree + len(rows) <= 10
    return tuple(rows), expr


def plain(value):
    if type(value) is tuple:
        return all(plain(part) for part in value)
    return type(value) in (int, str)


def verify(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    immutable = params.copy()
    expected = reference(source, params)
    result = read(source, params)
    assert params == immutable
    assert plain(result) and result == expected, (source, params, expected, result)


def fixed():
    yield "sum(0 for i in range(0))", {}
    yield "sum(  ((-1000000)) for r in range(1000000000000000) )", {}
    yield "  sum ( ((forinrange))   for   forinrange   in    range ( extent ) ) ", {"extent": 17}
    yield "sum(zero for forward in range(width))", {"zero": 0, "width": 12}
    yield "sum(x*-3--4*-5 + -0 for x in range(n))", {"n": 10**15}
    yield "sum(k*0*0-0-k+0 for k in range(1))", {}
    yield "sum(a-b-c+a-(b-c) for a in range(N) for b in range(a) for c in range(a+b))", {"N": 0}
    yield ("sum((a+b)*(c-d)*e-zero for a in range(n) for b in range(a) "
           "for c in range(a + a + 6*a + 8*b + 17 + 0) "
           "for d in range(pad + c + 1 + b + pad) "
           "for e in range(d + a + 4 * b + c + d + 6*d + q))",
           {"n": 10**15, "pad": 3, "q": 7, "zero": 0})
    yield ("sum((sum1+range2)*((inform-1)*before) for sum1 in range(count) "
           "for range2 in range(1*sum1+delta+sum1+7) "
           "for inform in range(range2+sum1+count))",
           {"count": 20, "before": -1000000, "delta": -2})
    yield "sum(i*i*i*i*i*i*i*i*i for i in range(12))", {}
    yield ("sum(a*(b*c) - (a*b)*c for a in range(length+length) "
           "for b in range(a+2*a+5*a) for c in range(b+1+a+6*b+a))",
           {"length": 500000000000000})
    yield "sum(" + "(" * 18 + "sign" + ")" * 18 + " for startinrange in range(9))", {"sign": -6}
    yield "sum(1-(2-(3-(4-(5-(-6))))) for point in range(0 + 0 + 0))", {}
    yield "sum(" + "0-" * 20 + "1 for x in range(2))", {}
    long_name = "x" + "9" * 388
    yield ("sum(" + long_name + " for " + long_name + " in range(0))").ljust(800), {}


def example(rng, size):
    family = rng.choice((
        ("i", "i1", "i10", "i01", "i1_0"),
        ("for1", "in2", "sum3", "range4", "forinrange"),
        ("before", "inside", "reform", "summary", "arrange"),
        ("Q", "q", "q_", "Q0", "Q_0"),
    ))
    indices = rng.sample(family, size)
    params = {}

    def gap(required=0):
        return " " * rng.randint(required, 3)

    def arithmetic(depth, budget):
        if depth and rng.randrange(4):
            share = rng.randint(0, budget)
            a = arithmetic(depth - 1, share)
            b = arithmetic(depth - 1, budget - share)
            text = a + gap() + rng.choice("+-*") + gap() + b
        elif budget and rng.randrange(2):
            text = rng.choice(indices)
        elif rng.randrange(2):
            text = rng.choice(("margin", "margin1", "sumFactor"))
            params[text] = rng.choice((-1000000, -31, -1, 0, 1, 56, 1000000))
        else:
            text = str(rng.choice((-1000000, -29, -1, 0, 3, 10, 1000000)))
        if rng.randrange(3) == 0:
            text = "(" + gap() + text + gap() + ")"
        return text

    source = gap() + "sum" + gap() + "(" + gap() + arithmetic(3, 10 - size)
    for i, name in enumerate(indices):
        parts = []
        for prior in indices[:i]:
            if rng.randrange(4) == 0:
                continue
            weight = rng.randint(1, 8)
            if weight > 1 and rng.randrange(3) == 0:
                parts.append(prior)
                weight -= 1
            parts.append(prior if weight == 1 else str(weight) + gap() + "*" + gap() + prior)
        if not parts or rng.randrange(2):
            if rng.randrange(2):
                parts.append("extent")
                params["extent"] = rng.randint(0, 10**15 - 100)
            else:
                parts.append(str(rng.randint(0, 99)))
        if rng.randrange(2):
            parts.append(str(rng.randint(0, 100)))
        rng.shuffle(parts)
        stop = (gap() + "+" + gap()).join(parts)
        source += gap(1) + "for" + gap(1) + name + gap(1) + "in" + gap(1)
        source += "range" + gap() + "(" + gap() + stop + gap() + ")"
    source += gap() + ")" + gap()
    if len(source) > 800:
        source = " ".join(source.split())
    return source, params


if __name__ == "__main__":
    rng = Random(287135)
    tests = tuple(fixed()) + tuple(example(rng, 1 + trial % 5) for trial in range(600))
    assert len({source for source, _ in tests}) >= 330
    for source, params in tests:
        verify(source, params)
    print(len(tests), "range totals agree with the independent reference")
