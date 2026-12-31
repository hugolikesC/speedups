"""Compare syntax trees, then check seating choices using separate receipts."""

import ast
import builtins
import keyword
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


TABLES = ("parties", "openings", "tickets", "trays")


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def shape(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, a, k = shape(node.left, rows)
    m, b, j = shape(node.right, rows)
    return n + m + 1, max(a, b) + 1, k * j if isinstance(node.op, ast.Mult) else k + j


def syntax():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    fn, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    returned, = (s.value for s in fn.body if isinstance(s, ast.Return))
    parsed, = ast.parse(SOURCE).body
    assert isinstance(parsed, ast.Expr)
    call = parsed.value
    assert ast.dump(returned) == ast.dump(call)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows = set()
    for clause, table, op in zip(gen.generators, TABLES, (None, ast.LtE, ast.Lt, ast.Eq)):
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        assert isinstance(clause.target, ast.Name) and not clause.is_async
        row = clause.target.id
        assert row not in rows and row not in TABLES
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
        if op is None:
            assert not clause.ifs
        else:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], op)
            other, = test.comparators
            pair = {field(test.left), field(other)}
            assert row in pair and len(rows & pair) == 1
        rows.add(row)
    nodes, depth, terms = shape(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def checked_data(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == set(TABLES)
    assert len(data["parties"]) == n
    for records in data.values():
        assert type(records) is tuple and 1 <= len(records) <= n
        for row in records:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(seats == adults + children and adults > 0
               for seats, adults, children, _ in data["parties"])
    return data


def receipts(data):
    """Sum admission takings and operating expenses independently."""
    assert max(map(len, data.values())) <= 16
    sales = expenses = 0
    valid = set()
    for window, food, guests, offer in product(data["openings"], data["trays"],
                                                data["parties"], data["tickets"]):
        seats, available, rate, cleaning = window
        category, adult_food, child_food, setup = food
        _, adults, children, voucher = guests
        blocks, adult_price, child_price, tier = offer
        minutes = 5 * blocks + 5
        if adults + children > seats or minutes > 5 * available or category != tier:
            continue
        valid.add((available, blocks))
        for _ in range(adults):
            sales += adult_price
            expenses += adult_food
        for _ in range(children):
            sales += child_price
            expenses += child_food
        sales -= voucher
        expenses += setup + cleaning + sum(rate for _ in range(0, minutes, 5))
    return sales - expenses, valid


def boundaries():
    data = {
        "parties": ((3, 1, 2, 100),),
        "openings": ((3, 7, 30, 50), (3, 6, 30, 50), (2, 7, 30, 50)),
        "tickets": ((6, 800, 500, 1),),
        "trays": ((1, 200, 100, 40), (0, 250, 130, 50)),
    }
    assert direct(data) == receipts(data)[0] == 1000
    data["openings"] = data["openings"][1:]
    assert direct(data) == receipts(data)[0] == 0
    data["parties"] = ((1, 1, 0, 250),)
    data["openings"] = ((8, 7, 90, 150),) * 2
    assert direct(data) == receipts(data)[0] == -940


if __name__ == "__main__":
    syntax()
    boundaries()
    for seed in (0, 1, 21, -3, 99, 301, 3821, 92132):
        for n in (1, 2, 3, 4, 5, 6, 8, 10):
            small = checked_data(seed, n)
            assert small == generate(seed, n)
            result = direct(small)
            expected, pairs = receipts(small)
            assert type(result) is int and result == expected and pairs
    sheet = checked_data(919, 16)
    expected, pairs = receipts(sheet)
    assert direct(sheet) == expected
    assert {(19, 6), (19, 12), (25, 6), (25, 12)} <= pairs
    checked_data(777, 8192)
    print("All syntax, schema, determinism and independent checks passed.")
