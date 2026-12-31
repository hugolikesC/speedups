"""Validate query shape and compare complete totals with itemized quotes."""

import ast
import builtins
from collections import Counter, defaultdict
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("enquiries", "adapters", "fleet", "leads")


def column(expr):
    assert isinstance(expr, ast.Subscript) and isinstance(expr.value, ast.Name)
    assert isinstance(expr.slice, ast.Constant)
    index = expr.slice.value
    assert type(index) is int and 0 <= index < 4
    return expr.value.id, index


def terms(expr, seen, depth=1):
    assert depth <= 16
    if isinstance(expr, ast.Subscript):
        seen.add(column(expr)[0])
        return 1, 1
    assert isinstance(expr, ast.BinOp)
    assert type(expr.op) in (ast.Add, ast.Sub, ast.Mult)
    left, a = terms(expr.left, seen, depth + 1)
    right, b = terms(expr.right, seen, depth + 1)
    return 1 + left + right, a * b if isinstance(expr.op, ast.Mult) else a + b


def check_syntax():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    source = Path(__file__).with_name("workload.py").read_text(encoding="utf8")
    module = ast.parse(source)
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    stmt, = ast.parse(SOURCE).body
    assert isinstance(stmt, ast.Expr) and isinstance(fn.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(fn.body[-1].value)

    call = stmt.value
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows = set()
    identifiers = set()
    filters = []
    for clause, table in zip(gen.generators, NAMES):
        assert isinstance(clause.target, ast.Name) and not clause.is_async
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        row = clause.target.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in identifiers
            identifiers.add(name)
        assert len(clause.ifs) == (1 if rows else 0)
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            left, right = column(test.left), column(test.comparators[0])
            assert {left[0], right[0]} - rows == {row} and left[0] != right[0]
            filters.append((left, type(test.ops[0]), right))
        rows.add(row)
    assert filters == [
        (("request", 0), ast.Eq, ("kit", 1)),
        (("kit", 2), ast.Eq, ("unit", 3)),
        (("cord", 1), ast.Gt, ("request", 1)),
    ]
    seen = set()
    nodes, expanded = terms(gen.elt, seen)
    assert nodes <= 64 and expanded == 7 and seen == rows


def schema(data, n):
    assert type(data) is dict and set(data) == set(NAMES)
    assert len(data["enquiries"]) == n
    for key, table in data.items():
        assert type(key) is str and type(table) is tuple and 1 <= len(table) <= n
        sample = table if n < 8192 else (table[0], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    if 16 <= n < 8192:
        requests = Counter(row[0] for row in data["enquiries"])
        adapters = Counter(row[1] for row in data["adapters"])
        assert any(count > 1 and adapters[key] > 1 for key, count in requests.items())


def itemized(data):
    # Index fitting options by their two ends. Price each component for
    # the whole hire and apply the voucher exactly once per alternative.
    kits = defaultdict(list)
    for fee, socket, plug, daily in data["adapters"]:
        kits[socket, plug].append((fee, daily))

    total = 0
    for socket, reach, days, voucher in data["enquiries"]:
        cords = [test + days * rate for rate, length, test, _ in data["leads"]
                 if length - reach >= 1]
        for _, daily, prep, plug in data["fleet"]:
            fitting = [fee + rate * days for fee, rate in kits[socket, plug]]
            base = prep + daily * days - voucher
            total += base * len(fitting) * len(cords)
            total += sum(fitting) * len(cords) + sum(cords) * len(fitting)
    return total


def main():
    check_syntax()
    for seed in (1, 2, 19, -7, 12345, 0):
        for n in (1, 2, 3, 4, 7, 8, 12, 16, 21, 29):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            result = direct(data)
            assert type(result) is int and result == itemized(data) > 0, (seed, n)

    # Only one adapter fits both ends. A length equal to the run is too short.
    fixture = {
        "enquiries": ((9, 150, 3, 200),),
        "adapters": ((100, 9, 55, 25), (201, 8, 55, 50), (80, 9, 56, 50)),
        "fleet": ((99, 2000, 250, 55),),
        "leads": ((50, 150, 20, 12), (150, 149, 30, 14)),
    }
    assert direct(fixture) == itemized(fixture) == 0
    fixture["leads"] += ((75, 151, 60, 15),)
    assert direct(fixture) == itemized(fixture) == 6510
    fixture["adapters"] += (fixture["adapters"][0],)
    assert direct(fixture) == itemized(fixture) == 13020
    schema(generate(5, 8192), 8192)
    print("Syntax, 60 tiny queries, three targeted totals and maximum generation passed.")


if __name__ == "__main__":
    main()
