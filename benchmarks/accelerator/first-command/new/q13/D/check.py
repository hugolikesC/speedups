"""Check the written comprehension and reconcile tiny invoices box by box."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assignments = [node for node in module.body if isinstance(node, ast.Assign)]
    source, = [node.value for node in assignments
               if isinstance(node.targets[0], ast.Name) and node.targets[0].id == "SOURCE"]
    assert isinstance(source, ast.Constant) and source.value == SOURCE
    assert len(SOURCE) <= 800 and SOURCE.isascii() and SOURCE.isprintable()
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    direct_def, = [item for item in module.body
                   if isinstance(item, ast.FunctionDef) and item.name == "direct"]
    result = direct_def.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)
    query = result.value
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    expression, = query.args
    assert isinstance(expression, ast.GeneratorExp)
    first, second = expression.generators
    assert (first.iter.id, second.iter.id) == ("manifest", "charges")
    assert not first.ifs
    condition, = second.ifs
    comparison, = condition.ops
    assert isinstance(comparison, ast.Eq)


def check_data(data, n):
    assert type(data) is dict and set(data) == {"manifest", "charges"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    lots = Counter(row[0] for row in data["manifest"])
    fees = Counter(row[0] for row in data["charges"])
    assert lots.keys() == fees.keys()
    assert max(fees.values()) <= 4
    if n >= 16:
        assert any(lots[key] >= 2 and fees[key] >= 2 for key in lots)
    plugged = {key for key, _, _, extra in data["charges"] if extra}
    chilled_calls = set()
    for key, boxes, empty, chilled in data["manifest"]:
        assert boxes > 0 and 0 <= empty <= boxes and 0 <= chilled <= boxes - empty
        if chilled:
            chilled_calls.add(key)
    assert chilled_calls == plugged


def invoice(data):
    # Build one price for each category, then post individual containers.
    prices = {}
    for key, full, vacant, electricity in data["charges"]:
        tariff = prices.setdefault(key, [0, 0, 0])
        tariff[0] += vacant
        tariff[1] += full + electricity
        tariff[2] += full
    total = 0
    for key, units, empties, refrigerated in data["manifest"]:
        for serial in range(units):
            if serial < empties:
                category = 0
            elif serial < empties + refrigerated:
                category = 1
            else:
                category = 2
            total += prices[key][category]
    return total


def check_totals():
    # Call 17 owes 4 loaded fees, 3 empty fees and 2 power supplements.
    # Its 30350 cents plus 2800 cents for call 18 give 33150 cents.
    example = {
        "manifest": ((17, 5, 1, 2), (17, 2, 2, 0), (18, 3, 0, 0), (18, 1, 1, 0)),
        "charges": ((17, 5100, 2900, 0), (17, 0, 0, 900),
                    (17, -100, -50, 0), (18, 800, 400, 0)),
    }
    assert direct(example) == invoice(example) == 33150
    for seed in (-29, -1, 0, 1, 13, 27, 845, 2**36 + 8):
        for n in (1, 2, 3, 4, 5, 8, 11, 15, 16, 19, 24, 31):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_data(data, n)
            actual = direct(data)
            assert type(actual) is int and actual == invoice(data), (seed, n)
    assert generate(2, 16) != generate(3, 16)


if __name__ == "__main__":
    check_source()
    check_totals()
    for size in (128, 513, 8192):
        batch = generate(91, size)
        check_data(batch, size)
        assert batch == generate(91, size)
