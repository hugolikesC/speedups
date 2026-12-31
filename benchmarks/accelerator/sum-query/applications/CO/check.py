"""Validate the written query and check it against an independent cost ledger."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def valid_name(name):
    return (name.isascii() and name.isidentifier() and not name.startswith("_")
            and not keyword.iskeyword(name) and name not in vars(builtins))


def field(node, rows):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in rows and isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        return 1, 1, 1, {field(node, rows)}
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    ln, ld, lt, ls = arithmetic(node.left, rows)
    rn, rd, rt, rs = arithmetic(node.right, rows)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return ln + rn + 1, max(ld, rd) + 1, terms, ls | rs


def check_source():
    assert type(SOURCE) is str and 1 <= len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in s.targets)]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef)
                 and s.name == "direct"]
    returned, = [s.value for s in ast.walk(function) if isinstance(s, ast.Return)]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(returned)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 3
    tables, rows = set(), set()
    for i, clause in enumerate(query.generators):
        assert not clause.is_async and isinstance(clause.target, ast.Name)
        assert isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert all(valid_name(name) for name in (row, table))
        assert row != table and {row, table}.isdisjoint(rows | tables)
        if i == 0:
            assert not clause.ifs
        else:
            predicate, = clause.ifs
            assert isinstance(predicate, ast.Compare)
            op, = predicate.ops
            assert type(op) is (ast.Eq if i == 1 else ast.NotEq)
            other, = predicate.comparators
            field(predicate.left, {row})
            field(other, rows)
        tables.add(table)
        rows.add(row)
    nodes, depth, terms, sources = arithmetic(query.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and sources == rows
    assert tables == {"canvases", "frames", "trims"}


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"canvases", "frames", "trims"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        assert len(table) == (min(n, 12) if name == "trims" else n)
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    for width, height, code, budget in data["canvases"]:
        assert 0 < width < height < 1000 and divmod(code, 1000) == (width, height)
        assert budget > 0
    for code, tone, cost, mounting in data["frames"]:
        width, height = divmod(code, 1000)
        assert 0 < width < height < 1000 and 0 <= tone < 6
        assert cost > 0 and mounting >= 0
    for item, tone, rate, setup in data["trims"]:
        assert item >= 0 and 0 <= tone < 6 and rate > 0 and setup >= 0


def ledger(data):
    """Decode frame dimensions and invoice the four sides separately."""
    stock = {}
    for opening, finish, cost, mounting in data["frames"]:
        stock.setdefault(divmod(opening, 1000), []).append((finish, cost + mounting))
    receipts = expenses = offers = 0
    for _, colour, rate, fitting in data["trims"]:
        for width, height, _, budget in data["canvases"]:
            sides = (width, height, width, height)
            material = sum(side * rate for side in sides)
            for finish, mounted in stock.get((width, height), ()):
                if finish == colour:
                    continue
                receipts += budget
                expenses += mounted + fitting + material
                offers += 1
    return receipts - expenses, offers


def main():
    check_source()
    queries = 0
    for seed in (-17, 0, 1, 19, 1234567):
        for n in (1, 2, 3, 4, 6, 7, 8, 11, 12, 15, 16, 19, 24):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            expected, offers = ledger(data)
            result = direct(data)
            assert type(result) is int and result == expected, (seed, n, expected, result)
            assert n == 1 or offers > 0
            if n >= 16:
                assert sum(row[2] == 30040 for row in data["canvases"]) >= 2
                assert sum(row[0] == 30040 for row in data["frames"]) >= 2
                assert len({row[1] for row in data["trims"]}) >= 3
            queries += 1

    # Matching colours are excluded. The two permitted offers earn 120
    # and lose 640 cents. The second canvas has no fitting frame.
    sample = {
        "canvases": ((30, 40, 30040, 3000), (20, 40, 20040, 5000)),
        "frames": ((30040, 2, 1800, 600), (30040, 3, 2700, 500)),
        "trims": ((0, 2, 1, 300), (1, 3, 2, 200)),
    }
    check_schema(sample, 2)
    assert ledger(sample) == (-520, 2) and direct(sample) == -520
    same_colour = {name: table[:1] for name, table in sample.items()}
    assert ledger(same_colour) == (0, 0) and direct(same_colour) == 0
    repeated = dict(sample, canvases=sample["canvases"][:1] * 2)
    assert ledger(repeated) == (-1040, 4) and direct(repeated) == -1040
    check_schema(generate(42, 8192), 8192)
    print(queries, "generated queries, three hand checks and large generation passed.")


if __name__ == "__main__":
    main()
