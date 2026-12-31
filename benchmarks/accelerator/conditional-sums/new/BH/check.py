"""Check the written quotation and a separate width-based calculation."""

import ast
import builtins
import inspect
import keyword
import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(__file__))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    call = ast.parse(SOURCE).body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(call) == ast.dump(function.body[-1].value)
    assert call.func.id == "sum"
    generator, = call.args
    loop, = generator.generators
    assert loop.target.id == "x" and not loop.ifs
    assert loop.iter.func.id == "range" and loop.iter.args[0].id == "n"
    names = set()
    coefficients = set()
    tests = set()

    def shape(node):
        if isinstance(node, ast.Name):
            if node.id != "x":
                names.add(node.id)
            return int(node.id == "x"), 1, 1
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 10**6
            return 0, 1, 1
        product = False
        if isinstance(node, ast.IfExp):
            test = node.test
            tests.add(ast.dump(test))
            assert len(test.ops) == 1 and isinstance(test.ops[0], (ast.Lt, ast.LtE, ast.Gt))
            assert test.comparators[0].value == 0
            triple = {v.id for v in ast.walk(test.left) if isinstance(v, ast.Name)} - {"x"}
            assert len(triple) == 3
            coefficients.update(triple)
            left, right = node.body, node.orelse
        else:
            assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
            left, right = node.left, node.right
            product = isinstance(node.op, ast.Mult)
        a, b, c = shape(left)
        d, e, f = shape(right)
        return (a+d if product else max(a, d)), max(b, e)+1, c+f+1

    degree, depth, count = shape(generator.elt)
    assert degree <= 8 and depth <= 24 and count <= 95 and len(tests) == 3
    assert len(coefficients) == 9 and names.isdisjoint(coefficients)
    for key in names | coefficients:
        assert key.isidentifier() and key[0].isalpha() and key != "n"
        assert not keyword.iskeyword(key) and not hasattr(builtins, key)
    return names, coefficients


def reference(p):
    # Recover the two stock widths from their sum and product.
    w, h, d = p["width"], p["height"], p["stride"]
    ends = 2*w - p["band_b"] // d
    product = p["band_c"] + w*(ends-w)
    gap = isqrt(ends*ends - 4*product)
    low, high = (ends-gap)//2, (ends+gap)//2
    assert low < high and low*high == product and low+high == ends
    limit = w - p["wide_c"]
    assert p["wide_a"] == 0 and p["wide_b"] == d and p["band_a"] == d*d

    # Beyond this width no minimum or stock discount can apply.
    threshold = max(limit, high, p["minimum_area"] // h)
    k = min(p["n"], max(0, (threshold-w)//d + 1))
    assert k <= 40
    price = 0
    for i in range(k):
        width, height = w+i*d, h+i
        unit = p["stock_price"] if low <= width <= high else p["custom_price"]
        price += max(width*height, p["minimum_area"]) * unit
        if width > limit:
            price += 2*height*p["tape_price"]

    # Sum all larger panels with integer first and second moments.
    w, h, r = w+k*d, h+k, p["n"]-k
    linear = r*(r-1)//2
    squares = r*(r-1)*(2*r-1)//6
    area = r*w*h + (w+d*h)*linear + d*squares
    return price + area*p["custom_price"] + 2*(r*h+linear)*p["tape_price"]


def main():
    names, coefficients = syntax()
    expected = names | coefficients | {"n"}
    assert len(expected) <= 64
    short = 0
    for n in (*range(34), 41, 60, 113, 10**15-1, 10**15):
        for seed in (-43, 0, 1, 2, 6, 13, 49, 101):
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == expected
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(v) is int for v in params.values())
            assert all(abs(params[k]) <= 10**6 for k in names)
            assert all(abs(params[k]) <= 10**30 for k in coefficients)
            assert params["area_a"] > 0 and params["band_a"] > 0
            target = reference(params)
            if n <= 113:
                answer = direct(params)
                assert type(answer) is int and answer == target
                short += 1
            else:
                assert params["area_c"] < 0 and params["wide_c"] < 0
                assert target > 2**64

    # Both stock endpoints qualify. Only the fourth panel exceeds the tape limit.
    hand = dict(n=4, width=16, height=18, stride=2, minimum_area=360,
                stock_price=20, custom_price=25, tape_price=30,
                area_a=2, area_b=52, area_c=-72,
                band_a=4, band_b=-12, band_c=8,
                wide_a=0, wide_b=2, wide_c=-4)
    assert direct(hand) == reference(hand) == 9000 + 7200 + 8000 + 12810
    assert generate(1, 13) != generate(2, 13)
    print(short, "small cases, hand quotation, syntax and large parameters passed")


if __name__ == "__main__":
    main()
