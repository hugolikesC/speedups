"""Check the query grammar and count every matching tuple with Python integers."""

import ast
import builtins
import keyword
import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(node, source):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    assert source[node.col_offset:node.end_col_offset] == str(node.value)
    return node.value


def field(node, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    key = decimal(node.slice, source)
    assert key <= 3
    return node.value.id, key


def dimensions(node, source, rows):
    """Count arithmetic nodes, levels and terms before any simplification."""
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        a, h, x = dimensions(node.left, source, rows)
        b, k, y = dimensions(node.right, source, rows)
        terms = x * y if isinstance(node.op, ast.Mult) else x + y
        return 1 + a + b, 1 + max(h, k), terms
    if isinstance(node, ast.Subscript):
        assert field(node, source)[0] in rows
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        number = decimal(node.operand, source)
        assert source[node.col_offset:node.end_col_offset] == "-" + str(number)
    else:
        decimal(node, source)
    return 1, 1, 1


def inspect_case(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    predicates = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                  ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
    rows, tables, guards = [], [], []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        new, table = clause.target.id, clause.iter.id
        for name in (new, table):
            assert name[0].isalpha() and not keyword.iskeyword(name)
            assert not hasattr(builtins, name) and name not in rows and name not in tables
        assert new != table
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            a = field(test.left, source)
            b = field(test.comparators[0], source)
            assert (a[0] == new and b[0] in rows) or (b[0] == new and a[0] in rows)
            guards.append((predicates[type(test.ops[0])], a, b))
        rows.append(new)
        tables.append(table)
    nodes, depth, terms = dimensions(gen.elt, source, rows)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert type(data) is dict and set(data) == set(tables)
    for table in data.values():
        assert type(table) is tuple and len(table) <= 256
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and abs(value) <= 1000000 for value in row)
    return gen.elt, rows, tables, guards, terms


def arithmetic(node, env):
    if isinstance(node, ast.Subscript):
        return env[node.value.id][node.slice.value]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    a = arithmetic(node.left, env)
    b = arithmetic(node.right, env)
    if isinstance(node.op, ast.Mult):
        return a * b
    if isinstance(node.op, ast.Add):
        return a + b
    return a - b


def exhaustive(expr, rows, tables, guards, data):
    pools = [data[name] for name in tables]
    assert prod(map(len, pools)) < 100000
    total = count = largest = 0
    for chosen in product(*pools):
        env = dict(zip(rows, chosen))
        if all(op(env[l][i], env[r][j]) for op, (l, i), (r, j) in guards):
            value = arithmetic(expr, env)
            total += value
            count += 1
            largest = max(largest, abs(value))
    return total, count, largest


def main():
    batch = cases()
    assert len(batch) == 8 and batch == cases()
    assert len({row[0] for row in batch}) == len({row[1] for row in batch}) == 8
    counts = {"sixth-residual": 224, "invoice-reversals": 5, "liner-clearance": 8,
              "midpoint-skew": 4, "pixel-pairs": 2, "extrusion-change": 2,
              "unflagged-sensors": 0, "cross-zone-rise": 15}
    used = set()
    answers = set()
    limit = 2**63
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 4
        label, source, data, expected = entry
        assert type(label) is str and label.isascii() and label.isprintable() and len(label) <= 32
        assert type(expected) is int
        expr, rows, tables, guards, terms = inspect_case(source, data)
        assert used.isdisjoint(rows + tables)
        used.update(rows + tables)
        value, count, largest = exhaustive(expr, rows, tables, guards, data)
        assert value == expected and count == counts[label], (label, value, count)
        answers.add(value)
        if label == "sixth-residual":
            assert terms == 64
        if label in ("invoice-reversals", "cross-zone-rise"):
            assert largest > limit and -limit <= value < limit
        if label == "unflagged-sensors":
            # Confirm that the empty table is the reason for the zero.
            filled = dict(data, incidents=((17, 2, 0, 0),))
            full, matches, _ = exhaustive(expr, rows, tables, guards, filled)
            assert matches == 2 and full == 4 * 1000097**2 * 1001400**2
    assert {-limit, limit, 0, 1} <= answers and min(answers) < -limit and max(answers) > limit
    print("OK, eight exact answers and matching tuple counts")


if __name__ == "__main__":
    main()
