"""Check the query shape, generated records and a per-stem mass balance."""

import ast
import builtins
from collections import Counter, defaultdict
import inspect
import keyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        assert field(node) in names
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    size_l, depth_l, terms_l = arithmetic(node.left, names)
    size_r, depth_r, terms_r = arithmetic(node.right, names)
    terms = terms_l * terms_r if isinstance(node.op, ast.Mult) else terms_l + terms_r
    return 1 + size_l + size_r, 1 + max(depth_l, depth_r), terms


def check_formula():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    query = expression.value
    definition, = ast.parse(inspect.getsource(direct)).body
    result = definition.body[-1]
    assert isinstance(result, ast.Return) and ast.dump(query) == ast.dump(result.value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    body, = query.args
    assert isinstance(body, ast.GeneratorExp) and len(body.generators) == 4
    rows = set()
    tables = set()
    for clause in body.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        if rows:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            operator, = condition.ops
            assert isinstance(operator, ast.Eq)
            right, = condition.comparators
            left_name, right_name = field(condition.left), field(right)
            assert ((left_name == row and right_name in rows)
                    or (right_name == row and left_name in rows))
        else:
            assert not clause.ifs
        rows.add(row)
        tables.add(table)
    size, depth, terms = arithmetic(body.elt, rows)
    assert size <= 64 and depth <= 16 and terms <= 12
    assert {part.id for part in ast.walk(body.elt) if isinstance(part, ast.Name)} == rows
    return tables


def check_tables(data, n, tables):
    assert type(data) is dict and set(data) == tables
    assert all(type(name) is str for name in data)
    assert len(data["orders"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    grade_ids = {g[0] for g in data["grades"]}
    vase_ids = {v[0] for v in data["vases"]}
    assert len(grade_ids) == len(data["grades"])
    assert len(vase_ids) == len(data["vases"])
    orders = Counter()
    parts = Counter()
    for design, vase_id, booked, cancelled in data["orders"]:
        assert vase_id in vase_ids and 0 <= cancelled <= booked and booked > 0
        orders[design] += 1
    for design, grade_id, stems, offset in data["recipes"]:
        assert grade_id in grade_ids and stems > 0 and -40 <= offset <= 50
        parts[design] += 1
    assert orders.keys() == parts.keys()
    if n >= 16:
        assert any(orders[key] > 1 and parts[key] > 1 for key in orders)


def mass_balance(data):
    grades = {key: (raw - trim, density) for key, raw, density, trim in data["grades"]}
    heights = {key: depth - gap + top for key, depth, gap, top in data["vases"]}
    components = defaultdict(list)
    for design, grade_id, stems, offset in data["recipes"]:
        components[design].append((grade_id, stems, offset))
    inbound = retained = 0
    for design, vase_id, booked, cancelled in data["orders"]:
        for _ in range(booked - cancelled):
            for grade_id, stems, offset in components[design]:
                prepared, density = grades[grade_id]
                finished = heights[vase_id] + offset
                assert 0 < finished < prepared
                for _ in range(stems):
                    inbound += prepared * density
                    retained += finished * density
    return inbound - retained


def main():
    tables = check_formula()
    example = {
        "orders": ((1, 3, 5, 2),),
        "recipes": ((1, 7, 2, -10),),
        "grades": ((7, 500, 10, 20),),
        "vases": ((3, 200, 10, 100),),
    }
    assert direct(example) == mass_balance(example) == 12000
    for seed in range(8):
        for n in (1, 2, 4, 8, 13, 16, 24, 32):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_tables(data, n, tables)
            answer = direct(data)
            assert type(answer) is int and answer == mass_balance(data)
    check_tables(generate(7, 8192), 8192, tables)


if __name__ == "__main__":
    main()
