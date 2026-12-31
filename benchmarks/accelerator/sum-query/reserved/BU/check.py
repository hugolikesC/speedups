"""Check the return scenarios with a separate book-by-book timeline."""

import ast
import builtins
from collections import Counter, defaultdict
import inspect
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("sacks", "journeys", "intakes")
ROWS = ("sack", "trip", "desk")


def arithmetic(node):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in ROWS
        assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
        assert 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    a, b, c = arithmetic(node.left)
    d, e, f = arithmetic(node.right)
    terms = c * f if isinstance(node.op, ast.Mult) else c + f
    return a + d + 1, max(b, e) + 1, terms


def check_formula():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    script = ast.parse(SOURCE)
    assert len(script.body) == 1 and isinstance(script.body[0], ast.Expr)
    call = script.body[0].value
    ret = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(ret, ast.Return) and ast.dump(call) == ast.dump(ret.value)
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    body, = call.args
    assert isinstance(body, ast.GeneratorExp) and len(body.generators) == 3
    assert len(set(ROWS + TABLES)) == 6
    for name in ROWS + TABLES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    for i, clause in enumerate(body.generators):
        assert not clause.is_async and clause.target.id == ROWS[i] and clause.iter.id == TABLES[i]
        assert len(clause.ifs) == int(i == 1)
    condition, = body.generators[1].ifs
    assert ast.dump(condition) == ast.dump(ast.parse("trip[1] == sack[1]").body[0].value)
    nodes, depth, terms = arithmetic(body.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12
    assert {node.id for node in ast.walk(body.elt) if isinstance(node, ast.Name)} == set(ROWS)


def timeline(data):
    # Set the departure from the final stop to time zero.
    on_board = defaultdict(list)
    for _, route, books, remaining in data["sacks"]:
        on_board[route].append([-60 * remaining] * books)
    total = 0
    for _, route, minutes, unloading in data["journeys"]:
        arrival = 60 * minutes + unloading
        for _, queued, scan, opening in data["intakes"]:
            ready = arrival + scan * queued
            for returns in on_board[route]:
                closing = ready + opening
                for _ in returns:
                    closing += scan
                for received in returns:
                    total += closing - received
    return total


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and len(table) == n
        indices = (0, n // 2, n - 1) if n == 8192 else range(n)
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4 and row[0] == i
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            assert row[2] > 0
    if n == 8192:
        return
    sacks = Counter(row[1] for row in data["sacks"])
    trips = Counter(row[1] for row in data["journeys"])
    assert sacks.keys() == trips.keys()
    if n >= 16:
        assert len(sacks) > 1
        assert min(sacks.values()) >= 2 and min(trips.values()) >= 2


def main():
    check_formula()
    example = {
        "sacks": ((0, 11, 2, 3), (1, 23, 7, 2)),
        "journeys": ((0, 11, 5, 15), (1, 77, 1, 30)),
        "intakes": ((0, 4, 8, 20), (1, 0, 6, 12)),
    }
    assert direct(example) == timeline(example) == 2 * (563 + 519)
    for seed in (-3201, 0, 1, 42, 2**65 + 17):
        for n in (1, 2, 3, 4, 5, 7, 9, 12, 16, 21):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == timeline(data)
    schema(generate(101, 8192), 8192)


if __name__ == "__main__":
    main()
