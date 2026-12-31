"""Validate the query, then value physical stock movements independently."""

import ast
import builtins
import keyword
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node):
    if isinstance(node, ast.Subscript):
        return 1, 1, 1, {field(node)}
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, x, left = arithmetic(node.left)
    b, k, y, right = arithmetic(node.right)
    terms = x * y if isinstance(node.op, ast.Mult) else x + y
    return 1 + a + b, 1 + max(h, k), terms, left | right


def check_syntax():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    binding, = [s for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(binding.value, ast.Constant) and binding.value.value == SOURCE
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(result.value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async and isinstance(clause.target, ast.Name)
        assert isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows | tables
        assert row != table and len(clause.ifs) == int(bool(rows))
        if rows:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            a, b = field(test.left), field(test.comparators[0])
            assert (a == row and b in rows) or (b == row and a in rows)
        rows.add(row)
        tables.add(table)
    assert tables == {"orders", "contents", "catalogue"}
    nodes, depth, terms, used = arithmetic(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms == 8 and used == rows


def validate(data, n):
    assert type(data) is dict and set(data) == {"orders", "contents", "catalogue"}
    assert all(type(name) is str for name in data)
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    orders, parts, stock = data["orders"], data["contents"], data["catalogue"]
    assert len(orders) == n
    sizes = {sku: size for sku, size, _, _ in stock}
    assert len(sizes) == len(stock)
    assert all(size > 0 and price > rebate >= 0 for _, size, price, rebate in stock)
    assert len({(kit, sku) for kit, sku, _, _ in parts}) == len(parts)
    for _, sku, packs, loose in parts:
        assert sku in sizes and 0 <= loose < sizes[sku] and packs >= 0 and packs + loose > 0
    recipes = Counter(p[0] for p in parts)
    demand = Counter(o[1] for o in orders)
    assert demand.keys() <= recipes.keys()
    assert all(min(sent, back) >= 0 and sent + back > 0 for _, _, sent, back in orders)
    if n >= 16:
        assert any(demand[k] > 1 and recipes[k] > 1 for k in demand)


def stock_ledger(data):
    """Unpack the kits and book issues and returns in separate ledgers."""
    assert len(data["orders"]) <= 24
    packets = {sku: [sku] * size for sku, size, _, _ in data["catalogue"]}
    kits = defaultdict(list)
    for kit, sku, packs, loose in data["contents"]:
        for _ in range(packs):
            kits[kit].extend(packets[sku])
        kits[kit].extend([sku] * loose)
    issued, restored = Counter(), Counter()
    for _, kit, sent, returned in data["orders"]:
        for sku in kits[kit]:
            issued[sku] += sent
            restored[sku] += returned

    def value(units):
        gross = sum(units[sku] * cost for sku, _, cost, _ in data["catalogue"])
        credits = sum(units[sku] * rebate for sku, _, _, rebate in data["catalogue"])
        return gross - credits

    return value(issued) - value(restored)


def examples():
    # Kit 4 contains fifteen pencils at 12 cents and two pads at 90 cents.
    issue = (2, 4, 3, 1)
    credit = (3, 4, 0, 1)
    pencil = (2, 5, 1, 0)
    for orders, expected in (((issue, credit, pencil), 372), ((credit,), -360),
                             ((issue, credit, credit), 0)):
        data = {
            "orders": orders,
            "contents": ((4, 20, 1, 3), (4, 21, 0, 2), (5, 20, 0, 1)),
            "catalogue": ((21, 4, 100, 10), (20, 12, 15, 3)),
        }
        assert direct(data) == stock_ledger(data) == expected


if __name__ == "__main__":
    check_syntax()
    examples()
    for seed in (-9, 0, 1, 2, 37, 938):
        for n in (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 24):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == stock_ledger(data), (seed, n)
    full = generate(51, 8192)
    validate(full, 8192)
    assert full == generate(51, 8192)
    print("Passed syntax, 72 generated ledger comparisons, three examples and full-size generation.")
