"""Compare a weekly inventory ledger with the clothing order comprehension."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def verify_formula():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    generator, = query.args
    assert isinstance(generator, ast.GeneratorExp)
    assert len(generator.generators) == 4
    assert [c.iter.id for c in generator.generators] == ["orders", "sizes", "changes", "weeks"]
    tests = [test for clause in generator.generators for test in clause.ifs]
    assert [type(test.ops[0]) for test in tests] == [ast.Eq, ast.Eq, ast.GtE]

    source = (HERE / "workload.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    actual, = (node.value for node in function.body if isinstance(node, ast.Return))
    assert ast.dump(actual) == ast.dump(query)


def verify_schema(data, n):
    assert type(data) is dict
    assert set(data) == {"orders", "sizes", "changes", "weeks"}
    assert len(data["changes"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)

    ids = {order[0] for order in data["orders"]}
    assert len(ids) == len(data["orders"])
    assert all(branches and packs for _, _, branches, packs in data["orders"])
    assert {row[0] for row in data["changes"]} == ids
    periods = {row[0] for row in data["weeks"]}
    assert periods == set(range(1, len(data["weeks"]) + 1))
    assert all(0 < a + b - c <= 7 for _, a, b, c in data["weeks"])
    assert all(day in periods and (added > 0) != (sent > 0)
               for _, day, added, sent in data["changes"])
    uses = Counter(row[1] for row in data["orders"])
    lines = Counter(row[0] for row in data["sizes"])
    assert uses.keys() == lines.keys()
    if n >= 16:
        assert any(uses[k] >= 2 and lines[k] >= 2 for k in uses)


def ledger(data):
    """Replay movements once and count the current garments each trading day."""
    per_pack = Counter()
    for code, _, tops, bottoms in data["sizes"]:
        per_pack[code] += tops
        per_pack[code] += bottoms

    per_carton = {}
    for number, code, branches, packs in data["orders"]:
        per_carton[number] = per_pack[code] * packs * branches

    deliveries = defaultdict(list)
    for number, week, booked, sent in data["changes"]:
        deliveries[week].append((number, booked, sent))

    outstanding = Counter()
    total = 0
    for week, weekdays, weekends, closed in sorted(data["weeks"]):
        for number, booked, sent in deliveries[week]:
            outstanding[number] += booked * per_carton[number]
            outstanding[number] -= sent * per_carton[number]
        assert all(balance >= 0 for balance in outstanding.values())
        for _ in range(closed, weekdays + weekends):
            total += sum(outstanding.values())
    return total


def main():
    verify_formula()
    for seed in (0, 1, -97, 321, 9871, 2**48 + 3):
        for n in (1, 2, 3, 4, 8, 12, 13, 16, 17, 28, 53):
            data = generate(seed, n)
            assert data == generate(seed, n)
            verify_schema(data, n)
            assert direct(data) == ledger(data) > 0

    # Five days at 48 garments, five days at 32, then six at zero.
    sample = {
        "orders": ((1, 10, 2, 3), (2, 10, 1, 2)),
        "sizes": ((10, 0, 1, 2), (10, 1, 1, 0)),
        "changes": ((2, 3, 0, 1), (1, 1, 2, 0), (1, 2, 0, 1),
                    (2, 2, 1, 0), (1, 3, 0, 1)),
        "weeks": ((3, 5, 2, 1), (1, 5, 1, 1), (2, 5, 0, 0)),
    }
    assert direct(sample) == ledger(sample) == 400
    sample["changes"] = ((1, 1, 3, 0), (1, 1, 0, 3))
    assert direct(sample) == ledger(sample) == 0

    verify_schema(generate(724, 8192), 8192)


if __name__ == "__main__":
    main()
