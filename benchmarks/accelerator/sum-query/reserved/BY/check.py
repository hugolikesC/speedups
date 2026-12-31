"""Check syntax and compare with a separate ledger for each machine."""

import ast
import sys
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


TABLES = ("runs", "presses", "dryers", "binders", "gridhours")


def terms(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.slice, ast.Constant) and node.slice.value in range(4)
        return 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    left, right = terms(node.left), terms(node.right)
    return left * right if isinstance(node.op, ast.Mult) else left + right


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    source, = (s.value for s in tree.body if isinstance(s, ast.Assign)
               and s.targets[0].id == "SOURCE")
    assert isinstance(source, ast.Constant) and source.value == workload.SOURCE
    assert len(source.value) <= 800 and source.value.splitlines() == [source.value]
    stmt, = ast.parse(source.value).body
    direct, = (s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    assert isinstance(stmt, ast.Expr) and isinstance(direct.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(direct.body[-1].value)
    query, = stmt.value.args
    assert tuple(loop.iter.id for loop in query.generators) == TABLES
    assert isinstance(query.generators[1].ifs[0].ops[0], ast.Eq)
    assert len(list(ast.walk(query.elt))) <= 64 and terms(query.elt) <= 12


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 16 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)


def by_machine(data):
    printing = drying = binding = 0
    for job, glue, machine, heater, grid in product(
        data["runs"], data["binders"], data["presses"], data["dryers"], data["gridhours"]
    ):
        stock, quantity, sheets, _ = job
        capacity, bind_start, per_book, _ = glue
        medium, system, press_start, press_rate = machine
        unit, heat_start, dry_rate, _ = heater
        if sheets > capacity or stock != medium or unit != system:
            continue
        sheet_count = quantity * sheets
        printing += (press_start + press_rate * sheet_count) * grid[2]
        drying += (heat_start + dry_rate * sheet_count) * grid[2]
        binding += (bind_start + per_book * quantity) * grid[2]
    return printing + drying + binding


def main():
    check_source()
    example = {
        "runs": ((1, 2, 3, 0),),
        "presses": ((1, 5, 10, 2),),
        "dryers": ((5, 4, 1, 0),),
        "binders": ((3, 6, 3, 0),),
        "gridhours": ((0, 0, 200, 500),),
    }
    # Six sheets consume 22 Wh at the press and 10 Wh at the dryer.
    # Binding two copies uses another 12 Wh.
    assert workload.direct(example) == by_machine(example) == 8800
    for seed in (0, 1, 2, -17, 25, 126, 901, 2**81 + 5):
        for n in range(1, 7):
            data = workload.generate(seed, n)
            schema(data, n)
            assert data == workload.generate(seed, n)
            result = workload.direct(data)
            assert type(result) is int and result == by_machine(data) and result > 0

        data = workload.generate(seed, 16)
        schema(data, 16)
        for table, key in (("runs", 0), ("presses", 0), ("presses", 1), ("dryers", 0)):
            counts = Counter(row[key] for row in data[table])
            assert len(counts) > 1 and min(counts.values()) >= 2

    schema(workload.generate(13, 8192), 8192)


if __name__ == "__main__":
    main()
