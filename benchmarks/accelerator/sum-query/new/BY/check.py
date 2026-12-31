"""Check the static query and independently price individual sales."""

import ast
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    source = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                  and node.targets[0].id == "SOURCE")
    assert isinstance(source, ast.Constant) and source.value == workload.SOURCE
    assert len(source.value) <= 800 and source.value.splitlines() == [source.value]
    statement, = ast.parse(source.value).body
    assert isinstance(statement, ast.Expr)
    query = statement.value.args[0]
    assert len(query.generators) == 4 and len(list(ast.walk(query.elt))) <= 64
    direct = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                  and node.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"orders", "lots", "boxes", "rates"}
    assert len(data["orders"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        sample = table if n <= 16 else (table[0], table[len(table) // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)


def ledger(data):
    # Expand quantities into individual sales and keep receipts and costs apart.
    receipts = expenses = 0
    for stock, carton, destination, service in product(
        data["lots"], data["boxes"], data["orders"], data["rates"]
    ):
        seller, wheels, mass, cost = stock
        origin, _, tare, packing = carton
        buyer, zone, requests, price = destination
        area, _, fixed, unit_price = service
        if seller == buyer or origin != seller or area != zone:
            continue
        package = cost + packing
        freight = fixed + mass * unit_price + tare * unit_price
        for _ in range(wheels):
            for _ in range(requests):
                receipts += price
                expenses += package + freight
    return receipts - expenses


def main():
    check_source()
    example = {
        "orders": ((1, 4, 2, 7500),),
        "lots": ((1, 9, 10, 4000), (3, 3, 12, 5000)),
        "boxes": ((3, 0, 3, 350), (1, 0, 2, 350)),
        "rates": ((3, 0, 250, 8), (4, 0, 300, 10)),
    }
    assert workload.direct(example) == ledger(example) == 10_200
    example["orders"] = ((1, 4, 2, 5200),) * 2
    assert workload.direct(example) == ledger(example) == -7_200

    for seed in (-7, 0, 1, 2, 13, 54, 701, 2**64 + 9):
        for n in (1, 2, 3, 4, 7, 8, 11, 16):
            data = workload.generate(seed, n)
            check_schema(data, n)
            assert data == workload.generate(seed, n)
            actual = workload.direct(data)
            assert type(actual) is int and actual == ledger(data), (seed, n)
            if n == 16:
                for shop, zone, _, _ in data["orders"]:
                    assert sum(row[0] != shop for row in data["lots"]) >= 2
                    assert sum(row[0] == zone for row in data["rates"]) >= 2
                for shop, _, _, _ in data["lots"]:
                    assert sum(row[0] != shop for row in data["orders"]) >= 2
                    assert sum(row[0] == shop for row in data["boxes"]) >= 2

    check_schema(workload.generate(37, 8192), 8192)
    print("Passed source, schema, determinism, 66 ledger comparisons and large generation.")


if __name__ == "__main__":
    main()
