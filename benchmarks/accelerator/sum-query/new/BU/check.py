"""Local checks for the lumber yard collection model."""

import ast
import builtins
from collections import Counter, defaultdict
import inspect
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("pickups", "routes", "desks", "trials")
ROWS = ("visit", "route", "desk", "lift")


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert node.value.id in ROWS and 0 <= node.slice.value <= 3
    return node.value.id, node.slice.value


def size(node):
    if isinstance(node, ast.Subscript):
        field(node)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = size(node.left)
    d, e, f = size(node.right)
    return a + d + 1, max(b, e) + 1, c * f if isinstance(node.op, ast.Mult) else c + f


def check_formula():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    call = parsed.body[0].value
    result = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(result, ast.Return) and ast.dump(result.value) == ast.dump(call)
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    expr, = call.args
    assert isinstance(expr, ast.GeneratorExp) and len(expr.generators) == 4
    assert len(set(TABLES + ROWS)) == 8
    for name in TABLES + ROWS:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    expected = (None, ("visit", 1), ("route", 1), ("route", 2))
    for i, clause in enumerate(expr.generators):
        assert clause.target.id == ROWS[i] and clause.iter.id == TABLES[i]
        assert not clause.is_async
        if i == 0:
            assert not clause.ifs
            continue
        condition, = clause.ifs
        assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
        assert isinstance(condition.ops[0], ast.Eq)
        assert field(condition.left) == (ROWS[i], 0)
        assert field(condition.comparators[0]) == expected[i]
    nodes, depth, terms = size(expr.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12
    assert {v.id for v in ast.walk(expr.elt) if isinstance(v, ast.Name)} == set(ROWS)


def check_data(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == set(TABLES)
    assert len(data["pickups"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    routes = {row[0] for row in data["routes"]}
    assert len(routes) == len(data["routes"])
    assert all(key in routes and bundles > 0 and elapsed > 0
               for _, key, bundles, elapsed in data["pickups"])
    for table, column in (("desks", 1), ("trials", 2)):
        counts = Counter(row[0] for row in data[table])
        assert all(seconds > 0 and freq > 0 for _, _, seconds, freq in data[table])
        assert all(counts[row[column]] >= min(2, n) for row in data["routes"])
        if n >= 16:
            assert len(counts) < len(routes)
    return data


def repeated_samples(rows):
    grouped = defaultdict(list)
    for category, _, seconds, frequency in rows:
        grouped[category].extend([seconds] * frequency)
    return grouped


def reference(data):
    # Treat each recorded repetition as a separate observation.
    paperwork = repeated_samples(data["desks"])
    handling = repeated_samples(data["trials"])
    route_map = {key: (office, machine, turns)
                 for key, office, machine, turns in data["routes"]}
    total = 0
    for _, key, bundles, elapsed in data["pickups"]:
        office, machine, turns = route_map[key]
        for duration in handling[machine]:
            loading = duration * turns * bundles
            for delay in paperwork[office]:
                predicted = delay + loading
                total += (predicted - elapsed) ** 2
    return total


def main():
    check_formula()
    example = {
        "pickups": ((7, 4, 2, 160),),
        "routes": ((4, 9, 1, 2), (5, 9, 1, 1)),
        "desks": ((9, 0, 100, 2), (3, 1, 250, 1)),
        "trials": ((1, 0, 12, 3), (1, 1, 18, 1), (1, 2, 15, 4), (8, 3, 22, 3)),
    }
    assert direct(example) == reference(example) == 1152
    for seed in (-37, 0, 1, 42, 2**60 + 9):
        for n in (1, 2, 3, 4, 6, 8, 12, 16, 19, 25):
            data = check_data(seed, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == reference(data)
    check_data(31, 8192)


if __name__ == "__main__":
    main()
