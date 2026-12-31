"""Check the recorded expression against individual return reservations."""

import ast
import builtins
import inspect
from keyword import iskeyword
from math import isqrt
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, generate


def shape(node, coefficients):
    if isinstance(node, ast.Name):
        assert node.id != "n"
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        test = node.test
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert isinstance(test.ops[0], (ast.Eq, ast.LtE, ast.Gt))
        assert isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value == 0
        expression = test.left
        assert isinstance(expression.op, ast.Add) and isinstance(expression.left.op, ast.Add)
        quadratic, linear = expression.left.left, expression.left.right
        for product in (quadratic.left, quadratic, linear):
            assert isinstance(product.op, ast.Mult) and product.right.id == "x"
        names = (quadratic.left.left.id, linear.left.id, expression.right.id)
        assert len(set(names)) == 3
        coefficients.update(names)
        left, right = node.body, node.orelse
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
    a, b, c = shape(left, coefficients)
    d, e, f = shape(right, coefficients)
    multiply = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
    return a + d + 1, max(b, e) + 1, c + f if multiply else max(c, f)


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    call = ast.parse(SOURCE, mode="eval").body
    body = ast.parse(inspect.getsource(direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(body[-1].value) == ast.dump(call)
    assert call.func.id == "sum" and not call.keywords
    generator, = call.args
    loop, = generator.generators
    assert not loop.ifs and not loop.is_async and loop.target.id == "x"
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    limit, = loop.iter.args
    assert limit.id == "n"
    coefficients = set()
    nodes, depth, degree = shape(generator.elt, coefficients)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(coefficients) == 9
    names = {obj.id for obj in ast.walk(generator.elt) if isinstance(obj, ast.Name)} - {"x"}
    assert all(key[0].isalpha() and key.isidentifier() and not iskeyword(key)
               and not hasattr(builtins, key) for key in names)
    return names | {"n"}, coefficients


def roots(p, name):
    # Recover the two booking boundaries from their sum and product.
    a, b, c = (p[name + suffix] for suffix in ("_a", "_b", "_c"))
    assert a == (-1 if name == "peak" else 1)
    combined, product = -a * b, a * c
    distance = isqrt(combined * combined - 4 * product)
    start = (combined - distance) // 2
    end = combined - start
    assert start * end == product
    return start, end


def validate(p, n, names, coefficients):
    assert type(p) is dict and set(p) == names and len(p) <= 64 and p["n"] == n
    assert 0 <= n <= 10**15 and all(type(v) is int for v in p.values())
    for key in names - {"n"}:
        assert abs(p[key]) <= (10**30 if key in coefficients else 1000000)
    assert 0 < p["held"] < p["capacity"]
    pause, duplicate = roots(p, "pause")
    first, last = roots(p, "tour")
    lower, upper = roots(p, "peak")
    assert 0 <= pause == duplicate <= n
    assert 0 <= first <= last <= max(0, n - 1)
    assert -1 <= lower < upper <= max(1, n)
    if n == 10**15:
        assert 0 < pause < n - 1 and 0 < lower < first < upper < n
        assert first < last < n - 1


def receipts(p):
    assert p["n"] <= 131
    pause, _ = roots(p, "pause")
    first, last = roots(p, "tour")
    lower, upper = roots(p, "peak")
    ticket = p["entry"]
    result = 0
    for slot in range(p["n"]):
        ticket += p["rate"]
        if slot == pause:
            continue
        for berth in range(p["capacity"]):
            if first <= slot <= last and berth < p["held"]:
                continue
            result += ticket
            if lower < slot < upper:
                result += p["premium"]
    return result


def check():
    names, coefficients = syntax()
    example = dict(n=5, capacity=4, held=2, entry=200, rate=200, premium=100,
                   tour_a=1, tour_b=-3, tour_c=2, peak_a=-1, peak_b=3, peak_c=0,
                   pause_a=1, pause_b=-6, pause_c=9)
    validate(example, 5, names, coefficients)
    assert direct(example) == receipts(example) == 1600 + 1400 + 1800 + 0 + 4800
    count = 0
    for seed in (-17, -1, 0, 1, 2, 7, 11, 23, 54, 86, 109, 10**17):
        for n in (*range(24), 32, 47, 64, 131):
            p = generate(seed, n)
            validate(p, n, names, coefficients)
            answer = direct(p)
            assert type(answer) is int and answer == receipts(p)
            assert p == generate(seed, n)
            count += 1
        for n in (10**15 - 1, 10**15):
            validate(generate(seed, n), n, names, coefficients)
    assert count >= 180 and generate(0, 17) != generate(1, 17)
    print("All checks passed")


if __name__ == "__main__":
    check()
