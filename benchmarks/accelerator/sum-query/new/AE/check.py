"""Check the static query and reconstruct retained volume by subtracting cuts."""

import ast
import builtins
import keyword
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("batches", "layers", "boards", "jigs")


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def measure(node):
    if isinstance(node, ast.Subscript):
        return 1, 1, 1, {field(node)}
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, t, a = measure(node.left)
    m, e, u, b = measure(node.right)
    terms = t * u if isinstance(node.op, ast.Mult) else t + u
    return n + m + 1, 1 + max(d, e), terms, a | b


def check_query():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    assignment, = (node for node in module.body if isinstance(node, ast.Assign))
    assert assignment.targets[0].id == "SOURCE" and isinstance(assignment.value, ast.Constant)
    assert assignment.value.value == SOURCE
    method, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    result, = (n.value for n in method.body if isinstance(n, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr) and ast.dump(statement.value) == ast.dump(result)
    assert isinstance(result, ast.Call) and isinstance(result.func, ast.Name)
    assert result.func.id == "sum" and len(result.args) == 1 and not result.keywords
    query = result.args[0]
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4
    previous = set()
    for clause, table in zip(query.generators, NAMES):
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        assert isinstance(clause.target, ast.Name) and not clause.is_async
        row = clause.target.id
        if previous:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            assert len(condition.ops) == 1 and isinstance(condition.ops[0], ast.Eq)
            pair = {field(condition.left), field(condition.comparators[0])}
            assert row in pair and len(previous & pair) == 1
        else:
            assert not clause.ifs
        previous.add(row)
    names = previous | set(NAMES)
    assert len(names) == 8
    for name in names:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    nodes, depth, terms, used = measure(query.elt)
    assert used == previous and nodes <= 64 and depth <= 16 and terms == 10


def cut_volume(data):
    boards = {k: (w, h, margin) for k, w, h, margin in data["boards"]}
    jigs = {k: (qty, w, h) for k, qty, w, h in data["jigs"]}
    assert len(boards) == len(data["boards"]) and len(jigs) == len(data["jigs"])
    total = 0
    for _, model, sold, spare in data["batches"]:
        pieces = [p for p in data["layers"] if p[0] == model]
        assert pieces
        for _, stock, pattern, thickness in pieces:
            width, height, edge = boards[stock]
            pockets, across, down = jigs[pattern]
            assert pockets * across < width - 2 * edge and down < height - 2 * edge
            remain = width * height * thickness
            # Remove two full-width strips, then the two shorter side strips.
            remain -= 2 * width * edge * thickness
            remain -= 2 * (height - 2 * edge) * edge * thickness
            for _ in range(pockets):
                remain -= across * down * thickness
            assert remain > 0
            total += sold * remain
            total += spare * remain
    return total


def schema(data, n):
    assert type(data) is dict and tuple(data) == NAMES
    assert len(data["batches"]) == n
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= n
        sample = rows if n <= 20 else (rows[0], rows[len(rows) // 2], rows[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)


def check():
    check_query()
    for seed in (-24, 1, 9, 55):
        for n in range(1, 21):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            if n >= 16:
                orders = Counter(r[1] for r in data["batches"])
                plies = Counter(r[0] for r in data["layers"])
                assert all(orders[k] > 1 and plies[k] > 1 for k in orders)
            actual = direct(data)
            assert type(actual) is int and actual == cut_volume(data)
    hand = {"batches": ((2, 1, 2, 1), (3, 1, 1, 0)),
            "layers": ((1, 8, 0, 5), (1, 8, 7, 10), (1, 8, 7, 10)),
            "boards": ((8, 120, 80, 10), (5, 140, 90, 4)),
            "jigs": ((0, 0, 0, 0), (7, 2, 20, 30))}
    assert direct(hand) == cut_volume(hand) == 504_000
    schema(generate(137, 8192), 8192)


if __name__ == "__main__":
    check()
