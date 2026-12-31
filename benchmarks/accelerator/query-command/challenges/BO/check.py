"""Validate the query grammar and count contributions by direct enumeration."""

import ast
import builtins
from itertools import product
import keyword
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def field(node, positions):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return positions[node.value.id], node.slice.value


def arithmetic_shape(node, positions):
    if isinstance(node, ast.Subscript):
        field(node, positions)
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.col_offset + 1 == node.operand.col_offset
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    nl, dl, tl = arithmetic_shape(node.left, positions)
    nr, dr, tr = arithmetic_shape(node.right, positions)
    terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
    return 1 + nl + nr, 1 + max(dl, dr), terms


def inspect_query(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert all(c.isascii() and (c.isalnum() or c in " _()[]*+-!=<>") for c in source)
    root = ast.parse(source, mode="eval").body
    assert isinstance(root, ast.Call) and isinstance(root.func, ast.Name)
    assert root.func.id == "sum" and not root.keywords
    generator, = root.args
    assert isinstance(generator, ast.GeneratorExp) and 1 <= len(generator.generators) <= 8
    for node in ast.walk(root):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            assert source[node.col_offset:node.end_col_offset] == str(node.value)

    predicates = {ast.Eq: operator.eq, ast.NotEq: operator.ne,
                  ast.Lt: operator.lt, ast.LtE: operator.le,
                  ast.Gt: operator.gt, ast.GtE: operator.ge}
    used = set(vars(builtins))
    positions = {}
    table_names = []
    tests = []
    for i, clause in enumerate(generator.generators):
        assert not clause.is_async and len(clause.ifs) <= (1 if i else 0)
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name[0].isalpha() and name.isascii() and name.isidentifier()
            assert name not in used and not keyword.iskeyword(name)
            used.add(name)
        positions[clause.target.id] = i
        table_names.append(clause.iter.id)
        for condition in clause.ifs:
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            rhs, = condition.comparators
            a, col = field(condition.left, positions)
            b, other = field(rhs, positions)
            assert (a == i and b < i) or (b == i and a < i)
            tests.append((a, col, predicates[type(op)], b, other))

    nodes, depth, terms = arithmetic_shape(generator.elt, positions)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert type(data) is dict and set(data) == set(table_names)
    tables = tuple(data[name] for name in table_names)
    for table in tables:
        assert type(table) is tuple and len(table) <= 256
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    assert prod(len(table) for table in tables) < 100000
    return generator.elt, positions, tables, tests


def amount(node, positions, rows):
    # Return the exact value and whether any part of this row calculation
    # exceeded the signed 64-bit range, even if a later operation cancels it.
    if isinstance(node, ast.Subscript):
        i, j = field(node, positions)
        return rows[i][j], False
    if isinstance(node, ast.Constant):
        return node.value, False
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value, False
    a, wide_a = amount(node.left, positions, rows)
    b, wide_b = amount(node.right, positions, rows)
    if isinstance(node.op, ast.Add):
        value = a + b
    elif isinstance(node.op, ast.Sub):
        value = a - b
    else:
        value = a * b
    return value, wide_a or wide_b or not -(1 << 63) <= value < 1 << 63


def direct(source, data):
    tree, positions, tables, tests = inspect_query(source, data)
    total = matches = wide = 0
    for rows in product(*tables):
        for i, j, compare, k, m in tests:
            if not compare(rows[i][j], rows[k][m]):
                break
        else:
            value, large = amount(tree, positions, rows)
            total += value
            matches += 1
            wide += int(large)
    return total, matches, wide


def main():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    labels, queries, totals = set(), set(), set()
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and 0 < len(label) <= 48
        assert label.isascii() and label.isprintable() and label not in labels
        assert type(expected) is int
        actual, matches, wide = direct(source, data)
        assert actual == expected, (label, actual, expected)
        required = {"One bulk reversal": 102, "Empty tariff list": 0}.get(label, 1)
        assert matches == required and wide == int(required > 0), (label, matches, wide)
        labels.add(label)
        queries.add((source, tuple(sorted(data.items()))))
        totals.add(actual)
    assert len(queries) == 8
    assert -(1 << 63) in totals and (1 << 63) - 1 in totals
    assert min(totals) < -(1 << 63) and max(totals) >= 1 << 63


if __name__ == "__main__":
    main()
