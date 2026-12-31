"""Check the written comprehension and a separate production ledger."""

import ast
import builtins
import inspect
import keyword
import sys
from fractions import Fraction
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def arithmetic(node, fields):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        fields.add((node.value.id, node.slice.value))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, fields)
    d, e, f = arithmetic(node.right, fields)
    return a + d + 1, 1 + max(b, e), c * f if isinstance(node.op, ast.Mult) else c + f


def check_source():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    tree = ast.parse(SOURCE)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    expression = tree.body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(function.body[-1].value) == ast.dump(expression)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    assert not expression.keywords and len(expression.args) == 1
    generator = expression.args[0]
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 4
    identifiers = set()
    fields = set()
    for clause in generator.generators:
        assert not clause.is_async and not clause.ifs
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        for name in (clause.target.id, clause.iter.id):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in identifiers
            identifiers.add(name)
        fields.update((clause.target.id, k) for k in range(4))
    used = set()
    nodes, depth, terms = arithmetic(generator.elt, used)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and fields == used


def check_ledger(data):
    # Reconcile a normalized expected usage for each ingredient stage.
    assert len(data["subscriptions"]) <= 20
    histories = tuple(data[name] for name in ("pastries", "buns", "biscuits"))
    yields = tuple(sum(run[3] for run in history) for history in histories)
    grams = Fraction(0)
    for item, history in enumerate(histories, 1):
        needed = sum(plan[0] * plan[item] for plan in data["subscriptions"])
        for stage in range(3):
            used = sum(run[stage] * run[3] for run in history)
            grams += Fraction(used, yields[item - 1]) * needed
    result = direct(data)
    assert type(result) is int and Fraction(result, prod(yields)) == grams


def verify(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data == generate(seed, n)
    assert set(data) == {"subscriptions", "pastries", "buns", "biscuits"}
    assert len(data["subscriptions"]) == n
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) >= 2
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            assert row[0] > 0 and row[3] > 0
    if n <= 20:
        check_ledger(data)


if __name__ == "__main__":
    check_source()
    for seed in (0, 7, 42, -315, 419, 57201, 971381):
        for size in (1, 2, 4, 5, 7, 9, 16, 20):
            verify(seed, size)
    verify(981, 8192)
    hand = {"subscriptions": ((2, 1, 2, 3),), "pastries": ((3, 1, 0, 10),),
            "buns": ((1, 1, 1, 20),), "biscuits": ((2, 0, 0, 5),)}
    assert direct(hand) == 32_000
    check_ledger(hand)
    print("All checks passed")
