"""Compare the catalogue formula with explicitly cut panels and size differences."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def source_check():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    syntax = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in syntax.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node.value for node in function.body if isinstance(node, ast.Return))
    expected = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(returned) == ast.dump(expected)
    assert expected.func.id == "sum" and len(expected.args) == 1
    gen = expected.args[0]
    assert len(gen.generators) == 3
    declared = set(generate(0, 0))
    indices = set()
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        name = clause.target.id
        assert name not in declared | indices
        assert clause.iter.func.id == "range" and len(clause.iter.args) == 1
        indices.add(name)
    names = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert names == declared | indices | {"range"}

    def counts(node):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            return 1, 1, 0
        if isinstance(node, ast.Name):
            assert node.id in declared | indices
            return 1, 1, int(node.id in indices)
        assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
        a, h, p = counts(node.left)
        b, k, q = counts(node.right)
        return 1+a+b, 1+max(h, k), p+q if isinstance(node.op, ast.Mult) else max(p, q)

    nodes, depth, degree = counts(gen.elt)
    assert nodes <= 50 and depth <= 16 and degree + 3 <= 9


def cut_panels(p):
    """Start with whole boards, then remove two half-depth slots at each joint."""
    n, c, t = p["n"], p["cell"], p["thickness"]
    assert n <= 8
    wood = 0
    for h in range(p["height"], p["height"] + n * p["rise"], p["rise"]):
        assert h % 2 == 0
        for a in range(1, n + 1):
            for b in range(1, a + 1):
                long_panel = ((a + 1)*c + a*t) * h * t
                short_panel = ((b + 1)*c + b*t) * h * t
                slot = (h // 2) * t * t
                wood += b * (long_panel - a * slot)
                wood += a * (short_panel - b * slot)
    return wood


def large_check(seed, n):
    # Summation over three affine ranges raises the degree in n from at
    # most three to at most six. Use the first seven Newton coefficients.
    p = generate(seed, n)
    values = [direct(dict(p, n=m)) for m in range(9)]
    total = 0
    for order in range(7):
        total += comb(n, order) * values[0]
        values = [b-a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    result = specialist(p)
    assert type(result) is int and result == total


def main():
    source_check()
    for seed in range(32):
        for n in range(9):
            params = generate(seed, n)
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(x) is int and 0 <= x <= 1000000 for x in params.values())
            before = params.copy()
            ans = direct(params)
            fast = specialist(params)
            assert type(ans) is type(fast) is int
            assert ans == fast == cut_panels(params)
            assert params == before
    for seed in (0, 17, 97):
        for n in (10**12 - 1, 10**12):
            large_check(seed, n)
    print("Verified 288 small catalogues and six large catalogues.")


if __name__ == "__main__":
    main()
