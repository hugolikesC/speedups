"""Validate the comprehension and price each complete reprint independently."""

import ast
import builtins
from collections import Counter
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = {"printings", "artwork", "charges", "reviews"}


def row_name(field):
    assert isinstance(field, ast.Subscript) and isinstance(field.value, ast.Name)
    assert isinstance(field.slice, ast.Constant) and type(field.slice.value) is int
    assert 0 <= field.slice.value <= 3
    return field.value.id


def inspect_math(node, references):
    if isinstance(node, ast.Subscript):
        references.add(row_name(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    n, h, terms = inspect_math(node.left, references)
    m, k, more = inspect_math(node.right, references)
    expansion = terms * more if isinstance(node.op, ast.Mult) else terms + more
    return n + m + 1, max(h, k) + 1, expansion


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    code = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in code.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    implementation, = (s for s in code.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    actual, = (s.value for s in implementation.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert ast.dump(query) == ast.dump(actual)
    assert isinstance(query, ast.Call) and not query.keywords
    assert isinstance(query.func, ast.Name) and query.func.id == "sum"
    expression, = query.args
    assert isinstance(expression, ast.GeneratorExp) and len(expression.generators) == 4
    names, tables = set(), set()
    for i, clause in enumerate(expression.generators):
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        var, table = clause.target.id, clause.iter.id
        for identifier in (var, table):
            assert identifier.isidentifier() and identifier.isascii() and identifier[0].isalpha()
            assert not iskeyword(identifier) and not hasattr(builtins, identifier)
        assert len(clause.ifs) == int(i > 0)
        for condition in clause.ifs:
            assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
            assert isinstance(condition.ops[0], ast.Gt if i == 3 else ast.Eq)
            linked = {row_name(condition.left), row_name(condition.comparators[0])}
            assert var in linked and len(linked & names) == 1
        names.add(var)
        tables.add(table)
    assert len(names | tables) == 8 and tables == TABLES
    references = set()
    count, depth, terms = inspect_math(expression.elt, references)
    assert references == names and count <= 64 and depth <= 16 and terms == 4


def schema(data, n):
    assert type(data) is dict and set(data) == TABLES
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    assert all(approved > start and count > 0 for start, _, approved, count in data["reviews"])


def verify_links(data):
    runs = Counter(row[0] for row in data["printings"])
    parts = Counter(row[0] for row in data["artwork"])
    jobs = Counter(row[1] for row in data["artwork"])
    rates = Counter(row[0] for row in data["charges"])
    assert runs.keys() == parts.keys() and jobs.keys() == rates.keys()
    assert min(min(runs.values()), min(parts.values()), min(jobs.values()), min(rates.values())) >= 2
    days = [r[2] for r in data["reviews"]]
    assert sum(r[1] < min(days) for r in data["printings"]) >= 2
    assert any(r[1] >= max(days) for r in data["printings"])


def independent(data):
    # Form an invoice per print run before considering any approval dates.
    assert max(map(len, data.values())) <= 25
    invoices = []
    for edition, lock, retail, spares in data["printings"]:
        cents = 0
        for title, tariff, copies, waste in data["artwork"]:
            if title != edition:
                continue
            for rate, _, flat, unit in data["charges"]:
                if rate == tariff:
                    cents += flat + waste * unit
                    cents += retail * copies * unit
                    cents += spares * copies * unit
        invoices.append((lock, cents))
    total = 0
    for _, _, approval, repetitions in data["reviews"]:
        for _ in range(repetitions):
            for lock, cents in invoices:
                if approval <= lock:
                    continue
                total += cents
    return total


def main():
    syntax()
    for n in (1, 2, 3, 4, 5, 8, 11, 16, 19, 25):
        for seed in (0, 1, 7, -93, 316, 2**46 + 9):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            if n >= 16:
                verify_links(data)
            value = direct(data)
            assert type(value) is int and value == independent(data) > 0
    # Only the late review counts. It incurs charges of 250 and 70 twice.
    fixture = {
        "printings": ((3, 20, 10, 2), (4, 45, 12, 1), (4, 36, 11, 3)),
        "artwork": ((3, 8, 2, 1), (3, 9, 1, 3), (4, 8, 2, 4)),
        "charges": ((8, 0, 100, 3), (8, 1, 50, 1), (9, 0, 40, 2)),
        "reviews": ((5, 1, 20, 6), (5, 2, 21, 2), (3, 1, 18, 1)),
    }
    assert direct(fixture) == independent(fixture) == 640
    schema(generate(104, 8192), 8192)
    print("Checks passed.")


if __name__ == "__main__":
    main()
