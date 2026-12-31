"""Check the static expressions against the handwritten sums and hand counts."""

import ast
import builtins
import keyword
import sys
from collections import Counter
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


# Group equal contributions and use their multiplicities.
HAND = {
    "squares": 4 * 49,
    "weighted": -54 - 54 + 2 * 24,
    "matched": 4 * 16 + 2 * 81,
    "interleaved": 9 * 26 + 35 + 4 * 27,
    "sixth": 1 + 0 + 64 + 729,
    "copies": 4 * 16 + 6 * 81,
    "residue": 2 * 10**12 + 1 + 9,
    "thirtytwo": 10**192 + 2**33,
}
COMPARISONS = {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    return node.value.id, index


def arithmetic(node, rows, uses):
    """Count arithmetic nodes, depth and terms before collecting like terms."""
    if isinstance(node, ast.Subscript):
        ref = field(node)
        assert ref[0] in rows
        uses[ref] += 1
        return 1, 1, 1
    if isinstance(node, (ast.Constant, ast.UnaryOp)):
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant)
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    ln, ld, lt = arithmetic(node.left, rows, uses)
    rn, rd, rt = arithmetic(node.right, rows, uses)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return 1 + ln + rn, 1 + max(ld, rd), terms


def check_query(query, data, operators):
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in rows and name not in tables
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert type(test.ops[0]) in COMPARISONS
            operators.add(type(test.ops[0]))
            left = field(test.left)[0]
            right = field(test.comparators[0])[0]
            assert (left == row and right in rows) or (right == row and left in rows)
        rows.add(row)
        tables.add(table)
    assert type(data) is dict and data.keys() == tables
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in record)
    assert prod(max(1, len(t)) for t in data.values()) <= 2048
    uses = Counter()
    nodes, depth, terms = arithmetic(gen.elt, rows, uses)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    assert max(uses.values()) >= 2
    return nodes, depth, terms


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    assert len({item[0] for item in batch}) == len({item[1] for item in batch}) == 8

    # Compare syntax trees only. The expression strings are never executed.
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    fn, = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "cases"]
    outputs = [s.value.value for s in fn.body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    operators = set()
    sizes = {}
    for item, output in zip(batch, outputs, strict=True):
        assert type(item) is tuple and len(item) == 4
        label, source, data, answer = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert type(source) is str and source.splitlines(keepends=False) == [source]
        assert len(source) <= 800 and source.isascii()
        assert isinstance(output, ast.Tuple)
        tag, text, mapping, direct = output.elts
        assert isinstance(tag, ast.Constant) and tag.value == label
        assert isinstance(text, ast.Constant) and text.value == source
        assert isinstance(mapping, ast.Dict)
        for key, value in zip(mapping.keys, mapping.values, strict=True):
            assert isinstance(key, ast.Constant) and isinstance(value, ast.Name)
            assert key.value == value.id
        query = ast.parse(source, mode="eval").body
        assert ast.dump(query) == ast.dump(direct), label
        sizes[label] = check_query(query, data, operators)
        assert type(answer) is int and answer == HAND[label], (label, answer)
    assert operators == COMPARISONS
    assert sizes["sixth"][2] == 64
    assert sizes["thirtytwo"] == (63, 16, 1)
    print("Eight matching expressions and hand totals verified.")


if __name__ == "__main__":
    main()
