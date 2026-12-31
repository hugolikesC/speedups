"""Validate each query and independently enumerate its small input."""

import ast
import builtins
from itertools import product
from keyword import iskeyword
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def identifier(name, seen):
    assert name.isascii() and name.isidentifier() and name[0].isalpha()
    assert not iskeyword(name) and not hasattr(builtins, name)
    assert name not in seen
    seen.add(name)


def field(node, source, live):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    name = node.value.id
    assert name in live
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    index = node.slice.value
    assert 0 <= index <= 3
    assert ast.get_source_segment(source, node.slice) == str(index)
    return name, index


def distribution(node, source, live):
    """Keep all signed terms, including duplicates, until validation is complete."""
    if isinstance(node, ast.Subscript):
        ref = field(node, source, live)
        return [(1, (ref,))], 1, 1
    if isinstance(node, (ast.UnaryOp, ast.Constant)):
        atom = node
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            atom = node.operand
        assert isinstance(atom, ast.Constant) and type(atom.value) is int
        assert 0 <= atom.value <= 1000000
        value = atom.value if atom is node else -atom.value
        assert ast.get_source_segment(source, node) == str(value)
        return [(value, ())], 1, 1
    assert isinstance(node, ast.BinOp)
    left, nl, dl = distribution(node.left, source, live)
    right, nr, dr = distribution(node.right, source, live)
    if isinstance(node.op, ast.Mult):
        assert len(left) * len(right) <= 64
        terms = [(a * b, tuple(sorted(x + y))) for (a, x), (b, y) in product(left, right)]
    else:
        assert isinstance(node.op, (ast.Add, ast.Sub))
        sign = -1 if isinstance(node.op, ast.Sub) else 1
        terms = left + [(sign * b, y) for b, y in right]
    assert len(terms) <= 64
    return terms, 1 + nl + nr, 1 + max(dl, dr)


def inspect_query(source, data, seen):
    assert type(source) is str and len(source) <= 800
    assert source.isascii() and source.isprintable()
    assert type(data) is dict
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    call = tree.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    generator = call.args[0]
    assert isinstance(generator, ast.GeneratorExp) and 1 <= len(generator.generators) <= 8
    comparisons = {
        ast.Eq: operator.eq, ast.NotEq: operator.ne,
        ast.Lt: operator.lt, ast.LtE: operator.le,
        ast.Gt: operator.gt, ast.GtE: operator.ge,
    }
    bindings = {}
    filters = []
    for clause in generator.generators:
        assert not clause.is_async and isinstance(clause.target, ast.Name)
        assert isinstance(clause.iter, ast.Name)
        name, table = clause.target.id, clause.iter.id
        identifier(name, seen)
        identifier(table, seen)
        rows = data[table]
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
        assert len(clause.ifs) <= int(bool(bindings))
        bindings[name] = table
        if clause.ifs:
            condition = clause.ifs[0]
            assert isinstance(condition, ast.Compare)
            assert len(condition.ops) == len(condition.comparators) == 1
            compare = comparisons[type(condition.ops[0])]
            a = field(condition.left, source, bindings)
            b = field(condition.comparators[0], source, bindings)
            assert (a[0] == name) != (b[0] == name)
            filters.append((a, compare, b))
    assert set(bindings.values()) == set(data)
    terms, nodes, depth = distribution(generator.elt, source, bindings)
    assert nodes <= 95 and depth <= 32
    groups = {}
    for coefficient, factors in terms:
        groups.setdefault(factors, []).append(coefficient)
    assert any(min(cs) < 0 < max(cs) and sum(cs) == 0 for cs in groups.values())
    return generator.elt, bindings, filters, terms


def original(node, rows):
    if isinstance(node, ast.Subscript):
        return rows[node.value.id][node.slice.value]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    x, y = original(node.left, rows), original(node.right, rows)
    if isinstance(node.op, ast.Mult):
        return x * y
    if isinstance(node.op, ast.Sub):
        return x - y
    return x + y


def verify(source, data, expected, seen):
    body, bindings, filters, terms = inspect_query(source, data, seen)
    tables = [data[table] for table in bindings.values()]
    assert prod(map(len, tables)) < 100000
    answer = 0
    matches = 0
    largest = 0
    for combination in product(*tables):
        rows = dict(zip(bindings, combination))
        if not all(test(rows[a][i], rows[b][j]) for (a, i), test, (b, j) in filters):
            continue
        matches += 1
        value = original(body, rows)
        parts = [c * prod(rows[name][i] for name, i in factors) for c, factors in terms]
        assert sum(parts) == value
        largest = max(largest, max(map(abs, parts)))
        answer += value
    assert answer == expected, (answer, expected)
    if matches:
        assert largest > (1 << 63) - 1
    else:
        assert () in tables
    return len(terms)


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    assert all(type(case) is tuple and len(case) == 4 for case in suite)
    assert len({case[0] for case in suite}) == len({case[1] for case in suite}) == 8
    identifiers = set()
    counts = []
    answers = set()
    for label, source, data, expected in suite:
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable()
        assert type(expected) is int
        counts.append(verify(source, data, expected, identifiers))
        answers.add(expected)
    assert max(counts) == 64
    assert -(1 << 63) in answers and (1 << 63) - 1 in answers
    assert min(answers) < -(1 << 63) and max(answers) >= 1 << 63
    print("Verified all eight formulas, cancellations and exact answers")


if __name__ == "__main__":
    main()
