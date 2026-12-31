"""Inspect the rail query and check it by cancelling and issuing tickets."""

import ast
import builtins
from collections import Counter
import inspect
from keyword import iskeyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def row_field(node, permitted):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in permitted
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows, used, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Subscript):
        used.add(row_field(node, rows))
        return 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        node = node.operand
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, left = arithmetic(node.left, rows, used, depth + 1)
    b, right = arithmetic(node.right, rows, used, depth + 1)
    return 1 + a + b, left * right if isinstance(node.op, ast.Mult) else left + right


def syntax():
    text = workload.SOURCE
    assert type(text) is str and 0 < len(text) <= 800 and text.splitlines() == [text]
    module = ast.parse(inspect.getsource(workload))
    source, = [stmt.value for stmt in module.body if isinstance(stmt, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in stmt.targets)]
    assert isinstance(source, ast.Constant) and source.value == text
    direct, = [f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct"]
    returned = direct.body[-1]
    assert isinstance(returned, ast.Return)
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert ast.dump(query) == ast.dump(returned.value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        assert row != table
        if rows:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
            assert isinstance(condition.ops[0], ast.Eq)
            names = {row_field(x, rows | {row}) for x in (condition.left, *condition.comparators)}
            assert row in names and len(names) == 2
        else:
            assert not clause.ifs
        rows.add(row)
        tables.add(table)
    assert tables == {"parties", "legs", "fares"}
    used = set()
    nodes, terms = arithmetic(gen.elt, rows, used)
    assert nodes <= 64 and terms == 5 and used == rows


def schema(data, n):
    assert type(data) is dict and set(data) == {"parties", "legs", "fares"}
    assert all(type(key) is str for key in data)
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert len(data["parties"]) == n
    codes = {code for code, *_ in data["fares"]}
    assert len(codes) == len(data["fares"])
    assert all(adult == 2 * child and child > 0 and bike >= 0
               for _, adult, child, bike in data["fares"])
    assert all(code in codes and times in (1, 2) and seat >= 0
               for code, _, times, seat in data["legs"])
    assert all(a != 0 and a * c >= 0 and a * b >= 0 and abs(b) <= abs(a + c)
               for _, a, c, b in data["parties"])
    entries = Counter(p[0] for p in data["parties"])
    sections = Counter(s[1] for s in data["legs"])
    assert entries.keys() == sections.keys()
    if n >= 16:
        assert any(entries[key] > 1 and sections[key] > 1 for key in entries)


def issue_tickets(data):
    # First revoke whole bookings. Charge only travellers still on the list.
    active = []
    for outing, adults, children, bikes in data["parties"]:
        if adults < 0:
            active.remove((outing, -adults, -children, -bikes))
        else:
            active.append((outing, adults, children, bikes))
    rates = {key: (adult, child, bike) for key, adult, child, bike in data["fares"]}
    total = 0
    for outing, adults, children, bikes in active:
        for code, leg_outing, journeys, seat in data["legs"]:
            if leg_outing != outing:
                continue
            adult, child, bicycle = rates[code]
            tickets = [adult] * adults + [child] * children
            for _ in range(journeys):
                total += sum(tickets) + len(tickets) * seat
                total += sum([bicycle] * bikes)
    return total


def hand_check():
    # Two identical bookings at 5,100 pence each, one at 1,900 and a refund.
    data = {
        "parties": ((4, 2, 1, 2), (4, 1, 0, 1), (9, 1, 2, 0),
                    (4, -1, 0, -1), (4, 2, 1, 2)),
        "legs": ((93, 4, 2, 25), (4, 4, 1, 0), (93, 9, 1, 100)),
        "fares": ((4, 300, 150, 0), (93, 800, 400, 50)),
    }
    assert issue_tickets(data) == workload.direct(data) == 12_100


if __name__ == "__main__":
    syntax()
    hand_check()
    for seed in (0, 1, -101, 88421, 2**38 + 31):
        for n in (1, 2, 3, 6, 8, 9, 16, 17, 24, 32, 8192):
            data = workload.generate(seed, n)
            schema(data, n)
            if n < 8192:
                assert data == workload.generate(seed, n)
                actual = workload.direct(data)
                assert type(actual) is int and actual == issue_tickets(data), (seed, n)
    print("Syntax, hand fares, 50 small queries and five full-size generation checks passed")
