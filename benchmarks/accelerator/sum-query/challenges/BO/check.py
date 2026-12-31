"""Verify the literal expressions, their handwritten counterparts and hand totals."""

import ast
import builtins
from collections import Counter
import keyword
from math import prod
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from stress import cases


# Independent hand calculations using the small groups in each fixture.
ANSWERS = {
    "copies": -3 * 5 * 3 * 3,
    # Both pairs have four matches. Their separate sums of products are 20 and 2.
    "cross": 2 * (20 * 4 + 7 * 3 - 5 * 1 - 4 * 2) - 4 * 4,
    # The two branches contribute 12 and 3. Each nonzero free row adds 6.
    "pairs": (12 + 3) * (0 + 1) * (6 + 6),
    # Three X,Y matches sum to 1 in Y. Eight R,S,T matches sum to 18 in T.
    "cancel": 2 * (1 * 8 - 3 * 18),
    "orphan": 0,
    "vacant": 0,
    # Five A,B,C paths and three D,E,F,G selections. The free signs sum to -1.
    "large": 5 * 3 * (-4 * 10**36),
    # Before copies, the first tree contributes 3 + 8 and the second 4 + 2.
    "expand": (3 + 8) * 8 * (4 + 2) * 2 * 3,
}
TERMS = {"copies": 1, "cross": 5, "pairs": 4, "cancel": 3,
         "orphan": 2, "vacant": 4, "large": 4, "expand": 64}
COMPARISONS = (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)


def valid_int(x):
    return type(x) is int and -1_000_000 <= x <= 1_000_000


def identifier(node):
    assert isinstance(node, ast.Name)
    s = node.id
    assert s.isascii() and s.isidentifier() and not s.startswith("_")
    assert not keyword.iskeyword(s) and not hasattr(builtins, s)
    return s


def column(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
    k = node.slice.value
    assert type(k) is int and 0 <= k < 4
    return identifier(node.value)


def dimensions(node, rows):
    if isinstance(node, ast.Subscript):
        assert column(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        a, h, m = dimensions(node.left, rows)
        b, k, n = dimensions(node.right, rows)
        terms = m * n if isinstance(node.op, ast.Mult) else m + n
        return 1 + a + b, 1 + max(h, k), terms
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        node = node.operand
    assert isinstance(node, ast.Constant) and valid_int(node.value)
    return 1, 1, 1


def grammar(call, label, data):
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    assert 1 <= len(generator.generators) <= 8
    root = {}
    tables = set()
    for clause in generator.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        row = identifier(clause.target)
        table = identifier(clause.iter)
        assert row != table and row not in root and row not in tables
        assert table not in root and table not in tables
        tables.add(table)
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            other, = test.comparators
            assert isinstance(op, COMPARISONS)
            left, right = column(test.left), column(other)
            assert (left == row) != (right == row)
            parent = right if left == row else left
            assert parent in root
            root[row] = root[parent]
        else:
            root[row] = row
    assert set(data) == tables
    sizes = sorted(Counter(root.values()).values())
    assert len(sizes) == 3 and sizes[0] == 1 and sizes[1] >= 2
    nodes, depth, terms = dimensions(generator.elt, root)
    assert nodes <= 64 and depth <= 16 and terms == TERMS[label] <= 64


def handwritten():
    tree = ast.parse((ROOT / "stress.py").read_text(encoding="utf-8"))
    function, = (s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "cases")
    for stmt in function.body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Yield):
            entry = stmt.value.value
            assert isinstance(entry, ast.Tuple)
            label, source, data, direct = entry.elts
            assert isinstance(label, ast.Constant) and isinstance(source, ast.Constant)
            assert isinstance(data, ast.Dict)
            for name, binding in zip(data.keys, data.values):
                assert isinstance(name, ast.Constant) and name.value == identifier(binding)
            yield label.value, source.value, direct


def main():
    samples = tuple(cases())
    statements = tuple(handwritten())
    assert len(samples) == len(statements) == 8 and tuple(cases()) == samples
    seen, texts = set(), set()
    for case, (name, text, direct) in zip(samples, statements):
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label == name and label not in seen
        assert label.isascii() and label.isalpha() and label.islower() and len(label) <= 12
        assert label.isidentifier() and not keyword.iskeyword(label)
        assert type(source) is str and source == text and source not in texts
        assert source.splitlines() == [source] and len(source) <= 800
        seen.add(label)
        texts.add(source)
        assert type(data) is dict and all(type(key) is str for key in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4 and all(map(valid_int, row))
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        statement, = ast.parse(source).body
        assert isinstance(statement, ast.Expr)
        assert ast.dump(statement.value) == ast.dump(direct), label
        grammar(statement.value, label, data)
        assert type(expected) is int and expected == ANSWERS[label], (label, expected)
    assert seen == set(ANSWERS) == set(TERMS)
    print("All eight expressions, component shapes and hand totals passed.")


if __name__ == "__main__":
    main()
