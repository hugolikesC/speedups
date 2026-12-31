"""Check the literal query, generated records and itemized shipping bills."""

import ast
import builtins
import inspect
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def shape(expr, names):
    if isinstance(expr, ast.Subscript):
        assert field(expr) in names
        return 1, 1, 1
    assert isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult))
    a, da, ta = shape(expr.left, names)
    b, db, tb = shape(expr.right, names)
    return 1 + a + b, 1 + max(da, db), ta * tb if isinstance(expr.op, ast.Mult) else ta + tb


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse(SOURCE)
    assert len(module.body) == 1 and isinstance(module.body[0], ast.Expr)
    query = module.body[0].value
    fn = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(query)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    names, rows = set(), set()
    for i, clause in enumerate(gen.generators):
        assert not clause.is_async and len(clause.ifs) == min(i, 1)
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert name not in names and not keyword.iskeyword(name) and not hasattr(builtins, name)
            names.add(name)
        if i:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert type(test.ops[0]) is (ast.GtE if i == 1 else ast.Eq)
            assert field(test.left) == clause.target.id and field(test.comparators[0]) in rows
        rows.add(clause.target.id)
    assert names - rows == {"bundles", "cartons", "tariffs"}
    assert {node.id for node in ast.walk(gen.elt) if isinstance(node, ast.Name)} == rows
    nodes, depth, terms = shape(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"bundles", "cartons", "tariffs"}
    assert len(data["bundles"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1000000 for x in row)
    return data


def invoices(data):
    assert len(data["bundles"]) <= 16
    original = consolidated = count = 0
    for base, rate, service, labour in data["tariffs"]:
        for band, limit, price, tare in data["cartons"]:
            if band != service:
                continue
            fixed = base + price + rate * tare
            for pieces, mass, separate, padding in data["bundles"]:
                if mass > limit:
                    continue
                count += 1
                original += separate
                consolidated += fixed + mass * rate
                for _ in range(pieces):
                    consolidated += padding + labour
    value = direct(data)
    assert type(value) is int and value == original - consolidated
    return count


def main():
    syntax()
    for seed in range(12):
        for n in (1, 2, 5, 9, 16):
            data = schema(seed, n)
            assert data == generate(seed, n)
            count = invoices(data)
            assert count > 0
            if n == 16:
                assert count >= 4 * 8 * 2
    assert generate(1, 9) != generate(2, 9)
    boundary = {
        "bundles": ((3, 20, 2100, 5),),
        "cartons": ((2, 20, 150, 3), (2, 19, 100, 2), (1, 21, 120, 2)),
        "tariffs": ((900, 7, 2, 18), (700, 8, 3, 16)),
    }
    assert invoices(boundary) == 1 and direct(boundary) == 820
    boundary["tariffs"] *= 2
    assert invoices(boundary) == 2 and direct(boundary) == 1640
    boundary["bundles"] += ((3, 20, 460, 5),)
    assert invoices(boundary) == 4 and direct(boundary) == 0
    schema(42, 8192)
    print("OK")


if __name__ == "__main__":
    main()
