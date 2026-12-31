"""Check the literal syntax and count discounted starts by interval lengths."""

import ast
import builtins
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def shape(node):
    if isinstance(node, ast.Name):
        assert node.id != "n"
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
    else:
        assert isinstance(node, ast.BinOp)
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
    a, b, c = shape(left)
    d, e, f = shape(right)
    product = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
    return 1+a+d, 1+max(b, e), c+f if product else max(c, f)


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 1024
    statement, = ast.parse(SOURCE).body
    tree = statement.value
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(tree) == ast.dump(fn.body[-1].value)
    assert tree.func.id == "sum" and not tree.keywords
    generator, = tree.args
    assert isinstance(generator, ast.GeneratorExp)
    loop, = generator.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(n)").body[0].value)
    nodes, depth, degree = shape(generator.elt)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    predicates = {ast.unparse(node.test) for node in ast.walk(tree)
                  if isinstance(node, ast.IfExp)}
    assert predicates == {
        "set_a * x * x + set_b * x + set_c < 0",
        "quiet_a * x * x + quiet_b * x + quiet_c <= 0",
        "sun_a * x * x + sun_b * x + sun_c > 0",
    }
    names = {v.id for v in ast.walk(tree) if isinstance(v, ast.Name)}
    names -= {"x", "range", "sum"}
    assert len(names) <= 64
    assert all(k.isascii() and k.isidentifier() and k[0].isalpha()
               and not iskeyword(k) and not hasattr(builtins, k) for k in names)
    return names


def roots(params, prefix):
    a, b, c = (params[prefix + suffix] for suffix in ("_a", "_b", "_c"))
    assert a > 0
    disc = b*b - 4*a*c
    difference = isqrt(disc)
    assert difference*difference == disc
    lo, r1 = divmod(-b-difference, 2*a)
    hi, r2 = divmod(-b+difference, 2*a)
    assert r1 == r2 == 0
    return lo, hi


def by_length(p):
    n = p["n"]
    a, b = roots(p, "set")
    c, d = roots(p, "quiet")
    e, f = roots(p, "sun")

    def length(left, right):
        return max(0, min(n, right) - max(0, left))

    prepared = length(a+1, b)
    quiet = length(c, d+1)
    shared = length(max(a+1, c), min(b, d+1))
    dark = n - length(e, f+1)
    if n == 10**15:
        assert 0 < shared < quiet < n and 0 < prepared < n and 0 < dark < n
    base = n * p["session"]
    credits = prepared * p["set_credit"] + (quiet-shared) * p["quiet_credit"]
    return base - credits + dark * p["lamp_fee"]


def validate(seed, n, names):
    params = generate(seed, n)
    assert type(params) is dict and set(params) == names and params["n"] == n
    assert params == generate(seed, n)
    for key, value in params.items():
        assert type(key) is str and type(value) is int
        if key == "n":
            assert 0 <= value <= 10**15
        elif key.endswith(("_a", "_b", "_c")):
            assert abs(value) <= 10**30
        else:
            assert abs(value) <= 10**6
    assert 0 < params["quiet_credit"] < params["set_credit"] < params["session"]
    expected = by_length(params)
    if n <= 300:
        amount = direct(params)
        assert type(amount) is int and amount == expected


def main():
    names = syntax()
    # Starts 2 to 4 get the larger credit, 5 and 6 get the smaller one.
    # Four starts need lamps. All nine start at 10000 cents.
    hand = dict(n=9, session=10000, set_credit=2000, quiet_credit=1000, lamp_fee=500,
                set_a=1, set_b=-6, set_c=5, quiet_a=1, quiet_b=-9, quiet_c=18,
                sun_a=1, sun_b=-10, sun_c=21)
    assert direct(hand) == by_length(hand) == 84000
    for seed in range(15):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 9, 12, 15, 17, 33, 48, 76, 125, 253):
            validate(seed, n, names)
        validate(seed, 10**15, names)
    print("Checks passed")


if __name__ == "__main__":
    main()
