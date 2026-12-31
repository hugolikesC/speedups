"""Validate the written comprehension and check tiny dispatch ledgers."""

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


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        names.add(field(node))
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, names)
    d, e, f = arithmetic(node.right, names)
    return a + d + 1, max(b, e) + 1, c * f if isinstance(node.op, ast.Mult) else c + f


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    expression = parsed.body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(expression) == ast.dump(function.body[-1].value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    assert len(expression.args) == 1 and not expression.keywords
    generator = expression.args[0]
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 3
    variables, tables, operators = set(), set(), []
    for clause in generator.generators:
        assert not clause.is_async and len(clause.ifs) == int(bool(variables))
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            left, right = field(test.left), field(test.comparators[0])
            assert (left == row and right in variables) or (right == row and left in variables)
            operators.append(type(test.ops[0]))
        variables.add(row)
        tables.add(table)
    assert len(variables | tables) == 6 and operators == [ast.Eq, ast.Gt]
    assert tables == {"bookings", "departures", "stacks"}
    used = set()
    nodes, depth, terms = arithmetic(generator.elt, used)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and used == variables


def ledger(data):
    assert len(data["bookings"]) <= 25
    income = expense = count = 0
    for ready, wash, rate, _ in data["stacks"]:
        for route, closing, freight, _ in data["departures"]:
            if ready >= closing:
                continue
            for _, required, rental, pickup in data["bookings"]:
                if required != route:
                    continue
                count += 1
                income += 24 * rental
                expense += freight + pickup + 24 * wash + rate * (closing - ready)
    return income - expense, count


def check(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data == generate(seed, n)
    assert set(data) == {"bookings", "departures", "stacks"}
    for records in data.values():
        assert type(records) is tuple and 1 <= len(records) <= n
        for row in records:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert len(data["bookings"]) == len(data["stacks"]) == n
    routes = {row[1] for row in data["bookings"]}
    assert routes == {row[0] for row in data["departures"]}
    if n <= 25:
        expected, count = ledger(data)
        actual = direct(data)
        assert type(actual) is int and actual == expected and count > 0
        if n >= 16:
            assert count >= 4 * n


if __name__ == "__main__":
    syntax()
    for size in (1, 2, 4, 7, 12, 16, 17, 25):
        for seed in (0, 8, -6, 271, 4900, 96731, 1000001):
            check(seed, size)
    check(943, 8192)
    boundary = {"bookings": ((7, 3, 60, 90),),
                "departures": ((3, 500, 210, 1), (8, 700, 120, 2)),
                "stacks": ((470, 10, 1, 5), (500, 8, 1, 6), (510, 9, 2, 7))}
    assert ledger(boundary) == (870, 1) and direct(boundary) == 870
    print("Comprehension, 56 small ledgers, exact cutoff and maximum generation passed")
