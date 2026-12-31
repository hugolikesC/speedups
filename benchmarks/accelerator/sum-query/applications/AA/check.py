"""Check source equivalence and price each tiny trip from separate line items."""

import ast
import builtins
import inspect
import keyword
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def shape(node, names):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in names
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1, {node.value.id}
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    nx, dx, tx, vx = shape(node.left, names)
    ny, dy, ty, vy = shape(node.right, names)
    terms = tx * ty if isinstance(node.op, ast.Mult) else tx + ty
    return nx + ny + 1, max(dx, dy) + 1, terms, vx | vy


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and isinstance(parsed[0], ast.Expr)
    query = parsed[0].value
    implementation = ast.parse(inspect.getsource(direct)).body[0]
    returned = implementation.body[-1]
    assert isinstance(returned, ast.Return) and ast.dump(query) == ast.dump(returned.value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords and len(query.args) == 1
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    variables, tables = [], []
    for clause in gen.generators:
        assert not clause.is_async and not clause.ifs
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        variables.append(clause.target.id)
        tables.append(clause.iter.id)
    assert len(set(variables + tables)) == 6
    for name in variables + tables:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    nodes, depth, terms, used = shape(gen.elt, variables)
    assert nodes <= 64 and depth <= 16 and terms == 12 and used == set(variables)
    assert tuple(tables) == ("jobs", "crews", "kits")


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data == generate(seed, n)
    assert tuple(data) == ("jobs", "crews", "kits")
    assert tuple(map(len, data.values())) == (n, (n + 3) // 4, (n + 7) // 8)
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= n
        if n >= 16:
            assert len(rows) >= 2
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    return data


def invoices(data):
    total = 0
    for job, crew, kit in product(data["jobs"], data["crews"], data["kits"]):
        length, ascent, drains, vehicle = job
        walking, climbing, lead, assistant = crew
        handling, clearing, carrying, supplies = kit
        elapsed = handling + ascent * climbing
        for _ in range(length):
            elapsed += walking + carrying
            elapsed += walking + carrying
        bill = vehicle
        for _ in range(drains):
            elapsed += clearing
            bill += supplies
        total += bill + lead * elapsed + assistant * elapsed
    return total


def main():
    syntax()
    for seed in (0, 1, 7, 19, 24, 97, 241, 1801):
        for n in (1, 2, 5, 9, 16, 17):
            data = validate(seed, n)
            result = direct(data)
            assert type(result) is int and result == invoices(data)
    sample = {"jobs": ((2, 1, 3, 1100),), "crews": ((7, 4, 55, 40),),
              "kits": ((10, 18, 1, 230),)}
    assert direct(sample) == invoices(sample) == 11_290
    duplicates = {name: rows * 2 for name, rows in sample.items()}
    assert direct(duplicates) == 8 * 11_290
    validate(95, 8192)
    print("Source equivalence, 48 tiny jobs, hand examples and generation passed.")


if __name__ == "__main__":
    main()
