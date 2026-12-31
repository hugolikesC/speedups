"""Check the published expression and an independent invoice calculation."""

import ast
import builtins
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def shape(node):
    """Count arithmetic nodes, depth and degree outside the predicates."""
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
        multiply = False
    elif isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
        multiply = isinstance(node.op, ast.Mult)
    elif isinstance(node, ast.Name):
        assert node.id != "n"
        return 1, 1, int(node.id == "x")
    else:
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 1000000
        return 1, 1, 0
    a, b, c = shape(left)
    d, e, f = shape(right)
    return 1 + a + d, 1 + max(b, e), c + f if multiply else max(c, f)


def source_contract():
    text = workload.SOURCE
    assert text.isascii() and len(text) <= 1024 and text.splitlines() == [text]
    source = ast.parse(text, mode="eval").body
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef)
                 and f.name == "direct")
    returned, = (node for node in function.body if isinstance(node, ast.Return))
    assert ast.dump(returned.value) == ast.dump(source)
    assert source.func.id == "sum" and len(source.args) == 1
    gen = source.args[0]
    loop, = gen.generators
    assert loop.target.id == "x" and ast.unparse(loop.iter) == "range(n)"
    assert not loop.ifs and not loop.is_async
    count, depth, degree = shape(gen.elt)
    assert count <= 95 and depth <= 24 and degree <= 8
    names = {node.id for node in ast.walk(source)
             if isinstance(node, ast.Name)} - {"sum", "range", "x"}
    assert len(names) <= 64
    assert all(name[0].isalpha() and not hasattr(builtins, name) for name in names)
    tests = [node.test for node in ast.walk(gen.elt) if isinstance(node, ast.IfExp)]
    assert len(tests) == 4
    coefficients = set()
    for test in tests:
        poly = test.left
        a, b, c = poly.left.left.left.left.id, poly.left.right.left.id, poly.right.id
        assert len({a, b, c}) == 3
        assert ast.unparse(poly) == f"{a} * x * x + {b} * x + {c}"
        assert len(test.ops) == 1 and ast.unparse(test.comparators[0]) == "0"
        coefficients.update((a, b, c))
    return names, coefficients


def invoice(p):
    # Sum the rising prices as an arithmetic progression. Charge the
    # rest at the ceiling and intersect the busy hours with paid hours.
    n, free, step = p["n"], p["grace"], p["rise"]
    paid = max(0, n - free)
    rising = min(paid, (p["ceiling"] - p["base"] + step - 1) // step)
    storage = rising * p["base"] + rising * (rising - 1) // 2 * step
    storage += (paid - rising) * p["ceiling"]
    center = p["pb"] // 2
    radius = isqrt(p["pc"] + center**2)
    assert radius**2 == p["pc"] + center**2
    first = max(free, center - radius + 1)
    busy = max(0, min(n, center + radius) - first)
    return p["wagons"] * (storage + busy * p["extra"]) + min(n, 2) * p["crew_fee"]


def check():
    names, coefficients = source_contract()
    for seed in range(256):
        for n in (seed, 10**15):
            p = workload.generate(seed, n)
            assert type(p) is dict and p.keys() == names and p["n"] == n
            assert p == workload.generate(seed, n)
            for name, value in p.items():
                assert type(value) is int
                if name != "n":
                    assert abs(value) <= (10**30 if name in coefficients else 10**6)
            if n < 256:
                total = workload.direct(p)
                assert type(total) is int and total == invoice(p), (seed, n)
            else:
                center = p["pb"] // 2
                assert p["pa"] == -1 and p["pc"] < 0 < p["pc"] + center**2
                assert p["ma"] == 1 and p["mb"] == 1 - n and p["mc"] == 0
                assert invoice(p) > 0
    print("Checks passed")


if __name__ == "__main__":
    check()
