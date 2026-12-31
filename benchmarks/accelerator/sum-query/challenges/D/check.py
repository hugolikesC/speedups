"""Check the static corpus, hand totals and the tied choices at each cutoff."""

import ast
import builtins
import keyword
import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

# Hand totals, accepted choices, and tied choices passing every other condition.
EXPECTED = {
    "cutoff": (5, 2, (2,)),
    "minimum": (-4, 3, (2,)),
    "cold": (22, 3, (2,)),
    "overtime": (0, 0, (4,)),
    "window": (16, 4, (3,)),
    "audit": (30, 5, (3,)),
    "offset": (0, 6, (3,)),
    "sequence": (17, 4, (5, 3)),
}
COMPARE = {ast.Eq: eq, ast.NotEq: ne, ast.Lt: lt, ast.LtE: le, ast.Gt: gt, ast.GtE: ge}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id, node.slice.value


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        assert field(node)[0] in names
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert type(node.operand.value) is int and 0 <= node.operand.value <= 1_000_000
        return 2, 2, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, p = arithmetic(node.left, names)
    m, e, q = arithmetic(node.right, names)
    terms = p * q if isinstance(node.op, ast.Mult) else p + q
    return 1 + n + m, 1 + max(d, e), terms


def coverage(gen, data):
    assert 1 <= len(gen.generators) <= 8
    tables, predicates = {}, []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.iter, ast.Name) and isinstance(clause.target, ast.Name)
        var, table = clause.target.id, clause.iter.id
        for name in (var, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in tables and name not in tables.values()
        assert var != table and table in data
        if clause.ifs:
            cond = clause.ifs[0]
            assert isinstance(cond, ast.Compare) and len(cond.ops) == len(cond.comparators) == 1
            op = type(cond.ops[0])
            a, b = field(cond.left), field(cond.comparators[0])
            assert op in COMPARE
            assert (a[0] == var and b[0] in tables) or (b[0] == var and a[0] in tables)
            predicates.append((a, op, b))
        tables[var] = table
    assert set(tables.values()) == set(data)
    nodes, depth, terms = arithmetic(gen.elt, tables)
    assert nodes <= 64 and depth <= 16 and terms <= 64

    strict = [i for i, (_, op, _) in enumerate(predicates) if op in (ast.Lt, ast.Gt)]
    assert strict
    ties = [0] * len(strict)
    accepted = 0
    for rows in product(*(data[t] for t in tables.values())):
        choice = dict(zip(tables, rows))
        pairs = [(choice[u][a], choice[v][b]) for (u, a), _, (v, b) in predicates]
        passed = [COMPARE[op](*pair) for (_, op, _), pair in zip(predicates, pairs)]
        if all(passed):
            accepted += 1
        elif passed.count(False) == 1:
            for j, i in enumerate(strict):
                if pairs[i][0] == pairs[i][1]:
                    ties[j] += 1
    return accepted, tuple(ties)


def main():
    module = ast.parse(Path(__file__).with_name("stress.py").read_text(encoding="utf-8"))
    written = {}
    for node in ast.walk(module):
        if isinstance(node, ast.Yield):
            label, text, _, direct = node.value.elts
            assert isinstance(label, ast.Constant) and isinstance(text, ast.Constant)
            written[label.value] = text.value, ast.dump(direct)
    batch = tuple(cases())
    assert len(batch) == len(written) == 8 and tuple(cases()) == batch
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        name, source, data, answer = case
        assert type(name) is str and name.isascii() and name.isidentifier() and name.islower()
        assert len(name) <= 24 and name not in seen and not keyword.iskeyword(name)
        seen.add(name)
        assert type(source) is str and 0 < len(source) <= 800
        assert "\n" not in source and "\r" not in source
        assert type(data) is dict and type(answer) is int
        for table, items in data.items():
            assert type(table) is str and type(items) is tuple
            for row in items:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        statements = ast.parse(source).body
        assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
        call = statements[0].value
        assert written[name] == (source, ast.dump(call))
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
        assert isinstance(call.args[0], ast.GeneratorExp)
        count, ties = coverage(call.args[0], data)
        assert (answer, count, ties) == EXPECTED[name], (name, answer, count, ties)
    assert seen == EXPECTED.keys()
    print("Passed eight static queries with nine strict comparison boundaries")


if __name__ == "__main__":
    main()
