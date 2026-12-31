"""Compare the literal strip sum with an independent geometric area count."""

import ast
import builtins
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def inspect_expr(node, tests):
    if isinstance(node, ast.Name):
        assert node.id != "n"
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        tests.append(ast.dump(node.test))
        left, right = node.body, node.orelse
        product = False
    else:
        assert isinstance(node, ast.BinOp)
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
        product = isinstance(node.op, ast.Mult)
    a, b, c = inspect_expr(left, tests)
    d, e, f = inspect_expr(right, tests)
    return a+d+1, max(b, e)+1, c+f if product else max(c, f)


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 1024
    statement, = ast.parse(SOURCE).body
    source = statement.value
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (v for v in module.body if isinstance(v, ast.FunctionDef) and v.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(source) == ast.dump(fn.body[-1].value)
    assert source.func.id == "sum" and not source.keywords
    expression, = source.args
    assert isinstance(expression, ast.GeneratorExp)
    loop, = expression.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(n)").body[0].value)
    tests = []
    count, depth, degree = inspect_expr(expression.elt, tests)
    assert count <= 95 and depth <= 24 and degree <= 8
    conditions = (
        "aisle_a*x*x + aisle_b*x + aisle_c == 0",
        "well_a*x*x + well_b*x + well_c < 0",
        "beam_a*x*x + beam_b*x + beam_c >= 0",
    )
    assert tests == [ast.dump(ast.parse(c).body[0].value) for c in conditions]
    names = {v.id for v in ast.walk(source) if isinstance(v, ast.Name)}
    names -= {"sum", "range", "x"}
    assert len(names) <= 64
    assert all(s[0].isalpha() and s.isidentifier() and not iskeyword(s)
               and not hasattr(builtins, s) for s in names)
    return names


def marks(p, prefix):
    assert p[prefix+"_a"] == 1
    total = -p[prefix+"_b"]
    product = p[prefix+"_c"]
    gap = isqrt(total*total - 4*product)
    lo, hi = (total-gap)//2, (total+gap)//2
    assert lo+hi == total and lo*hi == product
    assert 0 <= lo <= hi <= max(0, p["n"]-1)
    return lo, hi


def area(p):
    # Recover the individual markings. Count the longitudinal strips for
    # each lane and subtract each distinct crossing from those counts.
    n = p["n"]
    crossings = {x for x in marks(p, "aisle") if x < n}
    near, far = marks(p, "well")
    missing = max(0, far-near-1) - sum(near < x < far for x in crossings)
    freight = (n-len(crossings))*p["lanes"] - missing

    # Completing the square yields |2*x - last| <= sqrt(discriminant).
    last = p["beam_b"]
    assert last == max(n-1, 0) and p["beam_a"] == -1 and p["beam_c"] <= 0
    disc = last*last + 4*p["beam_c"]
    wide = 0
    if disc >= 0:
        radius = isqrt(disc)
        lo = (last-radius+1)//2
        hi = min(n-1, (last+radius)//2)
        wide = max(0, hi-lo+1) - sum(lo <= x <= hi for x in crossings)
    assert freight >= 0 and wide >= 0
    if n == 10**15:
        assert len(crossings) == 2 and 0 < missing < wide < n
    return freight * p["freight_dm"] * 10 + wide * p["car_dm"] * 20


def check(seed, n, names):
    p = generate(seed, n)
    assert type(p) is dict and set(p) == names and p["n"] == n
    assert p == generate(seed, n)
    for field, value in p.items():
        assert type(field) is str and type(value) is int
        if field == "n":
            assert 0 <= value <= 10**15
        elif field.endswith(("_a", "_b", "_c")):
            assert abs(value) <= 10**30
        else:
            assert abs(value) <= 10**6
    expected = area(p)
    if n <= 256:
        actual = direct(p)
        assert type(actual) is int and actual == expected


def main():
    names = syntax()
    # Crossings at 1 and 5 leave eight strips. The well takes one freight
    # lane at 4 and 6. Side lanes occupy five strips between 2 and 7.
    example = dict(n=10, lanes=3, freight_dm=32, car_dm=25,
                   aisle_a=1, aisle_b=-6, aisle_c=5,
                   well_a=1, well_b=-10, well_c=21,
                   beam_a=-1, beam_b=9, beam_c=-14)
    assert direct(example) == area(example) == 9540
    for seed in range(16):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 16, 23, 31, 59, 82, 101, 177, 256):
            check(seed, n, names)
        check(seed, 10**15, names)
    print("Checks passed")


if __name__ == "__main__":
    main()
