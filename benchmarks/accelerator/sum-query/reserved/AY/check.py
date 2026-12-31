"""Check source equivalence and the midpoint metric independently."""

import ast
import builtins
from collections import Counter
import inspect
import keyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def owner(field):
    assert isinstance(field, ast.Subscript) and isinstance(field.value, ast.Name)
    assert isinstance(field.slice, ast.Constant) and type(field.slice.value) is int
    assert 0 <= field.slice.value <= 3
    return field.value.id


def arithmetic(node, names):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        assert owner(node) in names
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, names)
    x, y, z = arithmetic(node.right, names)
    return a + x + 1, max(b, y) + 1, c * z if isinstance(node.op, ast.Mult) else c + z


def check_source():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    definition, = ast.parse(inspect.getsource(direct)).body
    result = definition.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(result, ast.Return)
    call = statement.value
    assert ast.dump(call) == ast.dump(result.value)
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    expression, = call.args
    assert isinstance(expression, ast.GeneratorExp) and len(expression.generators) == 3
    variables, tables = set(), set()
    for i, clause in enumerate(expression.generators):
        assert not clause.is_async
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and name[0].isalpha()
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in variables and name not in tables
        if i:
            test, = clause.ifs
            op, = test.ops
            right, = test.comparators
            assert isinstance(op, ast.Eq if i == 1 else ast.NotEq)
            pair = {owner(test.left), owner(right)}
            assert row in pair and len(pair & variables) == 1
        else:
            assert not clause.ifs
        tables.add(table)
        variables.add(row)
    assert tables == {"leads", "guests", "layouts"}
    nodes, depth, terms = arithmetic(expression.elt, variables)
    assert nodes <= 64 and depth <= 16 and terms == 9
    assert {node.id for node in ast.walk(expression.elt) if isinstance(node, ast.Name)} == variables


def check_tables(data, n):
    assert type(data) is dict and set(data) == {"leads", "layouts", "guests"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and len(table) == n
        sample = table if n <= 64 else table[:3] + table[-3:]
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    if 2 <= n <= 64:
        lead_shows = Counter(row[0] for row in data["leads"])
        layout_shows = Counter(row[0] for row in data["layouts"])
        assert lead_shows.keys() == layout_shows.keys()
        assert min(lead_shows.values()) >= 2 and min(layout_shows.values()) >= 2
        sockets = Counter(row[0] for row in data["guests"])
        assert len(sockets) >= 2
        if n >= 16:
            assert set(sockets) == set(range(5))
            assert all(0 < sockets[row[1]] <= n - 2 for row in data["leads"])


def independent(data):
    # Twice the sum of squared distances to the focus, less the squared
    # separation, is four times the squared distance of the midpoint.
    total = 0
    for slot, guest_x, guest_poses, _ in data["guests"]:
        for production, rod, lead_x, lead_poses in data["leads"]:
            if slot == rod:
                continue
            gap_squared = (guest_x - lead_x) ** 2
            for scene, focus, frames, _ in data["layouts"]:
                if scene != production:
                    continue
                distances = (guest_x - focus) ** 2 + (lead_x - focus) ** 2
                total += (2 * distances - gap_squared) * frames * guest_poses * lead_poses
    return total


def main():
    check_source()
    example = {
        "leads": ((6, 1, -170, 2),),
        "guests": ((2, 15, 3, 1), (1, -185, 4, 2)),
        "layouts": ((6, -79, 6, 1), (7, -8, 6, 2)),
    }
    # One valid pair, three half-millimetres off target for 36 frames.
    assert direct(example) == independent(example) == 324
    for seed in (0, 1, -1, 42, -5283, 77640, 2 ** 65, -2 ** 109):
        for n in (1, 2, 3, 5, 7, 9, 12, 16):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_tables(data, n)
            answer = direct(data)
            assert type(answer) is int and answer == independent(data)
        check_tables(generate(seed, 43), 43)
    check_tables(generate(37, 8192), 8192)


if __name__ == "__main__":
    main()
