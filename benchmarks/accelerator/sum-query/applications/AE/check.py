"""Check the static comprehension and compare it to itemized invoices."""

import ast
import builtins
import keyword
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("events", "packages", "quotes", "shipping")


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in rows
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, rows)
    x, y, z = arithmetic(node.right, rows)
    return 1 + a + x, 1 + max(b, y), c * z if isinstance(node.op, ast.Mult) else c + z


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    actual, = (s.value for s in function.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(actual)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows = []
    for clause, name in zip(gen.generators, NAMES):
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == name
        assert isinstance(clause.target, ast.Name)
        rows.append(clause.target.id)
    identifiers = rows + list(NAMES)
    assert len(set(identifiers)) == len(identifiers)
    for name in identifiers:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    assert {n.id for n in ast.walk(gen.elt) if isinstance(n, ast.Name)} == set(rows)
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms == 12


def check_data(data, n, sample=False):
    assert type(data) is dict and tuple(data) == NAMES
    assert len(data["events"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) >= 2
        rows = (table[0], table[len(table) // 2], table[-1]) if sample else table
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)


def invoice_total(data):
    assert len(data["events"]) <= 16
    receipts = expenses = 0
    for order, menu, prices, courier in product(*(data[k] for k in NAMES)):
        paid, gifts, nearby, remote = order
        receipts += paid * menu[3]
        expenses += prices[3] + nearby * courier[1] + remote * courier[2]
        prints = sum(prices[i] * menu[i] for i in range(3))
        for _ in range(paid + gifts):
            expenses += courier[0]
            expenses += prints
    return receipts - expenses


def check():
    check_source()
    for seed in (-33, 0, 1, 919):
        for n in range(1, 17):
            data = generate(seed, n)
            check_data(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == invoice_total(data)
    hand = {"events": ((2, 1, 1, 1),), "quotes": ((20, 150, 5, 500),),
            "shipping": ((40, 300, 600, 3),)}
    for price, expected in ((1800, 1390), (1105, 0), (900, -410)):
        hand["packages"] = ((3, 1, 4, price),)
        assert direct(hand) == invoice_total(hand) == expected
    check_data(generate(7, 8192), 8192, sample=True)


if __name__ == "__main__":
    check()
    print("Passed syntax, 64 invoice comparisons, three hand cases and a generation check.")
