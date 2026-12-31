"""Check the static query, input contract and tiny orders."""

import ast
import builtins
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_formula():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assignment = next(s for s in module.body if isinstance(s, ast.Assign))
    assert assignment.targets[0].id == "SOURCE"
    assert isinstance(assignment.value, ast.Constant)
    source = workload.SOURCE
    assert assignment.value.value == source
    assert source.isascii() and source.isprintable() and len(source) <= 800
    query = ast.parse(source, mode="eval").body
    direct = next(s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    returned = direct.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(query) == ast.dump(returned.value)
    assert query.func.id == "sum" and len(query.args) == 1
    clauses = query.args[0].generators
    assert [g.iter.id for g in clauses] == ["signs", "borders", "boards"]
    assert all(not g.ifs and not g.is_async for g in clauses)
    names = [node.id for g in clauses for node in (g.target, g.iter)]
    assert len(set(names)) == 6
    assert all(not name.startswith("_") and not hasattr(builtins, name) for name in names)


def check_shape(data, n, sampled=False):
    assert type(data) is dict and tuple(data) == ("signs", "borders", "boards")
    positions = (0, n // 2, n - 1) if sampled else range(n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    for i in positions:
        _, width, height, copies = data["signs"][i]
        _, thickness, nominal, measured = data["boards"][i]
        assert min(width, height, copies, thickness, measured) > 0
        assert min(data["borders"][i]) >= 0
        assert abs(measured - nominal) <= nominal // 25


def tiled_mass(data):
    # Split a cut blank into its centre, four strips and four corners.
    total = 0
    for sign, border, stock in product(data["signs"], data["borders"], data["boards"]):
        _, width, height, copies = sign
        left, right, top, bottom = border
        for w in (left, width, right):
            for h in (top, height, bottom):
                total += w * h * stock[3] * copies
    return total


def main():
    check_formula()
    for seed in (-19, 0, 1, 37, 104729, 2**48 + 5):
        for n in range(1, 9):
            data = workload.generate(seed, n)
            check_shape(data, n)
            assert data == workload.generate(seed, n)
            answer = workload.direct(data)
            assert type(answer) is int and answer == tiled_mass(data)

    # Two copies of a 120 by 180 mm blank at 750 g per square metre.
    order = {"signs": ((1, 100, 150, 2),), "borders": ((7, 13, 10, 20),),
             "boards": ((1, 5, 760, 750),)}
    assert workload.direct(order) == 32400000
    assert workload.direct({k: v * 2 for k, v in order.items()}) == 8 * 32400000
    for n in (16, 257, 8192):
        check_shape(workload.generate(27, n), n, sampled=True)
    print("OK")


if __name__ == "__main__":
    main()
