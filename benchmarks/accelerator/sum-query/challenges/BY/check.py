"""Check the literal queries, their direct counterparts and hand totals."""

import ast
import builtins
import keyword
import sys
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


# Hand totals from the individual matching rows, paired with expansion sizes.
# The two quartic products in residual cancel, leaving one end value per pair.
# In expanded the nonzero scale is -10**12. The first four factors contribute
# -4 twice and 10**24 once for that scale.
HAND = {
    "left_chain": (11 + 11 + 12, 3),
    "right_chain": (15 + 15 + 6, 3),
    "precedence": (-3 + 21 - 10, 3),
    "grouped": (21 - 9 - 18, 4),
    "signed": (-12 + 29 - 12, 5),
    "residual": (7 + 2 * (7 - 3), 3),
    "expanded": (-(10**12) * (10**24 - 8), 64),
    "empty_tail": (0, 5),
}


def identifier(node):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and name not in vars(builtins)
    return name


def field(node):
    assert isinstance(node, ast.Subscript)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return identifier(node.value)


def terms(node, rows):
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left = terms(node.left, rows)
        right = terms(node.right, rows)
        return left * right if isinstance(node.op, ast.Mult) else left + right
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
    else:
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant)
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
    return 1


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def check_query(source, data, direct):
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8
    rows, tables = set(), set()
    for clause in query.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        row, table = identifier(clause.target), identifier(clause.iter)
        assert row != table and not ({row, table} & (rows | tables))
        for test in clause.ifs:
            assert isinstance(test, ast.Compare)
            operator, = test.ops
            assert isinstance(operator, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            right, = test.comparators
            a, b = field(test.left), field(right)
            assert (a == row and b in rows) or (b == row and a in rows)
        tables.add(table)
        rows.add(row)

    assert type(data) is dict and set(data) == tables
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    assert len(list(ast.walk(query.elt))) <= 64 and depth(query.elt) <= 16
    size = terms(query.elt, rows)
    assert 1 <= size <= 64
    return size


def main():
    tree = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "cases")
    literals = [stmt.value.value for stmt in function.body if isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Yield)]
    results = tuple(cases())
    assert len(literals) == len(results) == 8 and results == tuple(cases())
    seen = set()
    for literal, result in zip(literals, results):
        assert type(result) is tuple and isinstance(literal, ast.Tuple)
        label, source, data, expected = result
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and not keyword.iskeyword(label) and label not in seen
        seen.add(label)
        name, text, mapping, direct = literal.elts
        assert isinstance(name, ast.Constant) and name.value == label
        assert isinstance(text, ast.Constant) and text.value == source
        assert isinstance(mapping, ast.Dict) and len(mapping.keys) == len(data)
        for key, value in zip(mapping.keys, mapping.values):
            assert isinstance(key, ast.Constant) and key.value == identifier(value)
        assert type(expected) is int
        size = check_query(source, data, direct)
        assert (expected, size) == HAND[label], (label, expected, size)
    assert seen == set(HAND)
    print("All eight static queries, expansion counts and hand totals passed.")


if __name__ == "__main__":
    main()
