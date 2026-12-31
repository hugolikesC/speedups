"""Validate the query and independently replay the panel measurements."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def inspect_expression(node, rows):
    """Count arithmetic nodes, depth and distributed terms before collection."""
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in rows
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1, {node.value.id}
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub))
    ln, ld, lt, ls = inspect_expression(node.left, rows)
    rn, rd, rt, rs = inspect_expression(node.right, rows)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return ln + rn + 1, max(ld, rd) + 1, terms, ls | rs


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assignment, = [s for s in module.body if isinstance(s, ast.Assign)]
    assert assignment.targets[0].id == "SOURCE"
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == SOURCE
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef)
                 and s.name == "direct"]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert isinstance(function.body[-1], ast.Return)
    call = statement.value
    assert ast.dump(function.body[-1].value) == ast.dump(call)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 3

    rows = ("order", "plan", "panel")
    tables = ("orders", "plans", "panels")
    assert len(set(rows + tables)) == 6
    for name in rows + tables:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    for i, clause in enumerate(query.generators):
        read = function.body[i]
        assert isinstance(read, ast.Assign) and read.targets[0].id == tables[i]
        assert read.value.value.id == "data" and read.value.slice.value == tables[i]
        assert not clause.is_async and clause.target.id == rows[i] and clause.iter.id == tables[i]
    assert not query.generators[0].ifs
    for clause, expected in zip(query.generators[1:], ("order[0] > plan[3]", "panel[1] == plan[1]")):
        test, = clause.ifs
        assert ast.dump(test) == ast.dump(ast.parse(expected).body[0].value)
    count, depth, terms, used = inspect_expression(query.elt, rows)
    assert count <= 64 and depth <= 16 and terms == 9 and used == set(rows)


def schema(data, n):
    assert type(data) is dict and set(data) == {"orders", "plans", "panels"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        assert len(table) == (min(n, 18) if name == "plans" else n)
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    for hours, target, barrels, area in data["orders"]:
        assert min(hours, target, barrels, area) > 0
    for code, finish, coats, duration in data["plans"]:
        assert code >= 0 and 0 <= finish < 6 and 1 <= coats <= 3 and duration > 0
    for serial, finish, before, after in data["panels"]:
        assert serial >= 0 and 0 <= finish < 6 and after > before > 0


def replay(data):
    """Build up the film one coat at a time and score individual barrels."""
    total = 0
    matched = 0
    for _, coating, initial, final in data["panels"]:
        for _, selected, passes, duration in data["plans"]:
            if coating != selected:
                continue
            reading = initial
            for _ in range(passes):
                reading += final - initial
            for hours, desired, quantity, area in data["orders"]:
                if duration + 1 <= hours:
                    error = abs(reading - (initial + desired))
                    for _ in range(quantity):
                        total += area * error ** 2
                    matched += 1
    return total, matched


def main():
    syntax()
    checks = 0
    for seed in (-13, 0, 1, 19, 987654):
        for n in (1, 2, 3, 5, 6, 7, 10, 12, 16, 18, 21):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            reference, matches = replay(data)
            result = direct(data)
            assert type(result) is int and result == reference, (seed, n, result, reference)
            assert matches > 0
            if n >= 16:
                first = [p for p in data["plans"] if p[1] == 0]
                assert sum(p[3] < 12 for p in first) >= 2
                assert sum(panel[1] == 0 for panel in data["panels"]) >= 2
                assert min(order[0] for order in data["orders"]) >= 12
            checks += 1

    # Only the first order and first plan leave an hour for inspection.
    # The permitted panels miss the target by four and two micrometres.
    example = {
        "orders": ((13, 60, 2, 100), (12, 60, 1, 100)),
        "plans": ((0, 1, 2, 12), (1, 2, 1, 13)),
        "panels": ((0, 1, 4000, 4028), (1, 1, 4100, 4131), (2, 2, 4000, 4080)),
    }
    assert replay(example) == (4000, 2) and direct(example) == 4000
    late = dict(example, orders=example["orders"][1:])
    assert replay(late) == (0, 0) and direct(late) == 0
    exact = dict(example, panels=((0, 1, 4400, 4430),))
    assert replay(exact) == (0, 1) and direct(exact) == 0
    schema(generate(5, 8192), 8192)
    print(checks, "generated queries, three hand cases and large generation passed.")


if __name__ == "__main__":
    main()
