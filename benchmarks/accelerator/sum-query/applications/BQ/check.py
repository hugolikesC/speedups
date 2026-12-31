"""Check the stored query without executing source text."""

import ast
import builtins
import keyword
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, used):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        used.add(field(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, x = arithmetic(node.left, used)
    m, e, y = arithmetic(node.right, used)
    terms = x * y if isinstance(node.op, ast.Mult) else x + y
    return n + m + 1, 1 + max(d, e), terms


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    statement, = (s for s in function.body if isinstance(s, ast.Return))
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    call = expression.value
    assert ast.dump(call) == ast.dump(statement.value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows, tables, ops = set(), set(), set()
    for clause in gen.generators:
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows | tables
        assert row != table and not clause.is_async and len(clause.ifs) == int(bool(rows))
        if clause.ifs:
            check, = clause.ifs
            assert isinstance(check, ast.Compare)
            op, = check.ops
            other, = check.comparators
            pair = {field(check.left), field(other)}
            assert row in pair and len(pair & rows) == 1
            ops.add(type(op))
        rows.add(row)
        tables.add(table)
    assert ops == {ast.GtE, ast.Eq} and tables == {"panels", "rolls", "glues", "tapes"}
    used = set()
    nodes, depth, terms = arithmetic(gen.elt, used)
    assert used == rows and nodes <= 64 and depth <= 16 and terms <= 12


def catalogue(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"panels", "rolls", "glues", "tapes"}
    assert data == generate(seed, n)
    assert max(map(len, data.values())) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(0 < lost < wet for _, _, wet, lost in data["glues"])
    return data


def weigh(data):
    """Start with the full wet blank, then remove offcuts and evaporated mass."""
    assert max(map(len, data.values())) <= 16
    total = 0
    pairs = set()
    for panel, tape, glue, roll in product(data["panels"], data["tapes"],
                                          data["glues"], data["rolls"]):
        width, length, palette, grams = panel
        usable, density, surface, lot = roll
        colour, lap, linear, _ = tape
        _, family, wet, lost = glue
        if width > usable or colour != palette or family != surface:
            continue
        pairs.add((width, lot))
        blank = length * usable * density
        scrap = length * (usable - width) * density
        perimeter = sum(cm * linear for cm in (width, length, width, length, lap))
        total += grams * 1000 + blank - scrap + perimeter
        total += length * width * wet
        total -= length * width * lost
    if len(data["panels"]) >= 16:
        assert {(60, 1), (80, 1), (60, 2), (80, 2)} <= pairs
    return total


def exact_fit():
    sample = {
        "panels": ((80, 120, 2, 1250),),
        "rolls": ((80, 50, 3, 1), (79, 60, 3, 2), (120, 50, 3, 3)),
        "glues": ((1, 3, 28, 8), (2, 4, 35, 7)),
        "tapes": ((2, 5, 260, 1), (1, 5, 270, 2)),
    }
    # The exact fit and wider roll have identical mass once trimmed.
    assert direct(sample) == weigh(sample) == 2 * 2_027_300
    sample["rolls"] = sample["rolls"][1:2]
    assert direct(sample) == weigh(sample) == 0


if __name__ == "__main__":
    syntax()
    exact_fit()
    for seed in (0, 1, 2, 17, 49, -5, 902, 10287):
        for n in (1, 2, 3, 5, 8, 11, 13, 16):
            data = catalogue(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == weigh(data) > 0
    catalogue(257, 8192)
    print("Verified syntax, two boundary cases, 64 small catalogues and full-size generation.")
