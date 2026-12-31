"""Validate static syntax, multiplicity and totals without executing query text."""

import ast
import builtins
import keyword
import sys
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


# Independent calculations grouped by the repeated values.
HAND = {
    "receipts": (3 - 1) * 115,
    "constant": -3 * 4**3 * 2**5,
    "matches": (3 * 2 - 1) * (2 * 10 - 4) - 2 * 7,
    "bounds": 2 * 16 * 4 - 12 * 2,
    "exclude": 6 * (-14) - 2 * 15,
    "chain": 3 * (2 * 57 + 33) + 2 * (2 * 49),
    "balance": (2 * 8 * 3 - 3 * 4 * 4) * (2 - 3),
    "polynomial": 36 * 2_000_000**2 * 1_000_001**2 * 2**2,
}
COMPARISONS = {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE}


def static_queries():
    # Compare the literal source with the actual final argument of each yield.
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    definition, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "cases"]
    queries = {}
    for node in ast.walk(definition):
        if isinstance(node, ast.Yield):
            assert isinstance(node.value, ast.Tuple)
            label, text, _, answer = node.value.elts
            assert isinstance(label, ast.Constant) and isinstance(text, ast.Constant)
            statement, = ast.parse(text.value).body
            assert isinstance(statement, ast.Expr)
            assert ast.dump(statement.value) == ast.dump(answer)
            assert label.value not in queries
            queries[label.value] = (text.value, statement.value)
    return queries


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        node = node.operand
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, x = arithmetic(node.left, rows)
    b, k, y = arithmetic(node.right, rows)
    return a + b + 1, max(h, k) + 1, x * y if isinstance(node.op, ast.Mult) else x + y


def grammar(query, data, operators):
    assert isinstance(query, ast.Call) and not query.keywords
    assert isinstance(query.func, ast.Name) and query.func.id == "sum"
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    names, rows, tables = set(), set(), set()
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        for variable in (clause.target, clause.iter):
            assert isinstance(variable, ast.Name)
            name = variable.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
        row = clause.target.id
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert type(test.ops[0]) in COMPARISONS
            operators.add(type(test.ops[0]))
            left, right = field(test.left), field(test.comparators[0])
            assert (left == row and right in rows) or (right == row and left in rows)
        rows.add(row)
        tables.add(clause.iter.id)
    assert tables == set(data)
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and 1 <= terms <= 64
    return terms


def check():
    batch = tuple(cases())
    assert batch == tuple(cases()) and len(batch) == 8
    queries = static_queries()
    assert set(queries) == set(HAND)
    assert len({text for text, _ in queries.values()}) == 8
    seen, operators = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and len(label) <= 16 and label not in seen
        seen.add(label)
        assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
        assert source == queries[label][0]
        assert type(data) is dict and all(type(k) is str for k in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
            assert len(set(table)) < len(table)
        combinations = prod(max(1, len(t)) for t in data.values())
        assert combinations <= 2048
        if label == "constant":
            assert combinations == 2048 and len(data) == 8
        terms = grammar(queries[label][1], data, operators)
        if label == "polynomial":
            assert terms == 64
        if label == "receipts":
            rows = data["ledger"]
            assert rows[0] is rows[3] and rows[0] == rows[2] and rows[0] is not rows[2]
        if label == "balance":
            # Deliberately discard multiplicities to check the contrast.
            distinct = sum(line[1] * weight[1] * shift[1]
                           for line in set(data["lines"])
                           for weight in set(data["weights"]) if weight[2] == line[0]
                           for shift in set(data["shifts"]))
            assert distinct == -24
        assert type(expected) is int and expected == HAND[label], (label, expected, HAND[label])
    assert operators == COMPARISONS and seen == set(HAND)


if __name__ == "__main__":
    check()
    print("All eight static queries matched their handwritten expressions and hand totals.")
