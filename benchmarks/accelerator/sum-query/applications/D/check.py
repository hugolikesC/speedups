"""Validate query syntax and compare small invoices with exact fractions."""

import ast
import builtins
import keyword
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def arithmetic(node, variables):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in variables
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1, {node.value.id}
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    x, d, p, left = arithmetic(node.left, variables)
    y, e, q, right = arithmetic(node.right, variables)
    terms = p * q if isinstance(node.op, ast.Mult) else p + q
    return x + y + 1, max(d, e) + 1, terms, left | right


def syntax():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE] and not SOURCE.endswith(("\r", "\n"))
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and isinstance(parsed[0], ast.Expr)
    call = parsed[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    names, variables, tables = set(), set(), set()
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        for name in (clause.target, clause.iter):
            assert isinstance(name, ast.Name)
            s = name.id
            assert s.isascii() and s.isidentifier() and not s.startswith("_")
            assert not keyword.iskeyword(s) and s not in vars(builtins) and s not in names
            names.add(s)
        variables.add(clause.target.id)
        tables.add(clause.iter.id)
    count, depth, terms, used = arithmetic(gen.elt, variables)
    assert count <= 64 and depth <= 16 and terms <= 12 and used == variables
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    source = next(s for s in module.body if isinstance(s, ast.Assign)
                  and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(source.value, ast.Constant) and source.value.value == SOURCE
    fn = next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(call)
    return tables


def invoice(data):
    # Add the frame volume, four edge strips and two full face pads.
    cents = Fraction()
    for w, h, depth, copies in data["orders"]:
        for rim, face, materials, labour in data["kits"]:
            sides = 2 * rim * h * depth
            ends = 2 * rim * (w + 2 * rim) * depth
            pads = 2 * face * (w + 2 * rim) * (h + 2 * rim)
            volume = Fraction(w * h * depth + sides + ends + pads, 1_000_000)
            for pickup, handling, rate, frequency in data["routes"]:
                parcel = materials + labour + handling + volume * rate
                cents += frequency * (pickup + copies * parcel)
    return cents * 1_000_000


def check(seed, n, names):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == names
    assert max(map(len, data.values())) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) > 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 1 <= v <= 1_000_000 for v in row)
    if n <= 20:
        assert data == generate(seed, n)
        actual = direct(data)
        assert type(actual) is int and actual == invoice(data)


if __name__ == "__main__":
    names = syntax()
    for seed in range(12):
        for n in (1, 3, 8, 16, 20):
            check(seed, n, names)
    check(219, 8192, names)
    job = {"orders": ((40, 50, 4, 2),), "kits": ((5, 3, 100, 150),),
           "routes": ((500, 75, 20000, 3),)}
    assert direct(job) == invoice(job) == 7_050_000_000
    print("Passed syntax, 60 small invoices, large generation and one hand example")
