"""Check expression syntax and compare all eight results with hand calculations."""

import ast
import builtins
import keyword
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


# Group the arithmetic by pivot rather than listing all permitted combinations.
# The second number counts additive terms before collecting like terms.
HAND = {
    "strict": (2 * (2 * 2) + 3, 1),
    "inclusive": (2 * (3 * 4) + 4 * 2 + 2 * 4, 1),
    "halfopen": (2 * 9 + 4 * 14, 2),
    "weighted": ((-2) * (-8) + (-1) * 2 + (-6) * (-16), 4),
    "disjoint": (0, 1),
    "nested": (4 * (-6) * 1 + (-3) * (-10) * (-2), 1),
    "nearmax": ((8 + 1 + 1) * 2 + (8 + 1 + 8), 64),
    "fanout": ((-6 * 16 + (2 - 3) * 54 + 3 * 12) * (-3 + 1), 1),
}


def identifier(name):
    assert type(name) is str and name.isascii() and name.isidentifier()
    assert not name.startswith("_") and not keyword.iskeyword(name)
    assert name not in vars(builtins)


def field(node, rows):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in rows and isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    return node.value.id, index


def shape(node, rows):
    """Count nodes, maximum depth and terms in the distributed expression."""
    if isinstance(node, ast.Subscript):
        field(node, rows)
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        shape(node.operand, rows)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    ln, ld, lt = shape(node.left, rows)
    rn, rd, rt = shape(node.right, rows)
    return ln + rn + 1, max(ld, rd) + 1, lt * rt if isinstance(node.op, ast.Mult) else lt + rt


def check_query(call, data, expected_terms):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    assert 1 <= len(generator.generators) <= 8
    used, rows, tables = set(), set(), set()
    directions = {}
    for clause in generator.generators:
        assert not clause.is_async and isinstance(clause.target, ast.Name)
        assert isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            identifier(name)
            assert name not in used
            used.add(name)
        assert len(clause.ifs) <= 1
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            right_node, = test.comparators
            left = field(test.left, rows | {row})
            right = field(right_node, rows | {row})
            assert (left[0] == row) != (right[0] == row)
            if not isinstance(op, (ast.Eq, ast.NotEq)):
                # Normalise operand order to classify new rows below or above
                # the same earlier field, regardless of which side it occupies.
                new_on_left = left[0] == row
                parent = right if new_on_left else left
                below = new_on_left == isinstance(op, (ast.Lt, ast.LtE))
                directions.setdefault(parent, set()).add(below)
        tables.add(table)
        rows.add(row)
    assert tables == set(data)
    assert any(sides == {False, True} for sides in directions.values())
    nodes, depth, terms = shape(generator.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms == expected_terms <= 64


def check_data(data):
    assert type(data) is dict
    for name, table in data.items():
        identifier(name)
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    choices = prod(max(1, len(table)) for table in data.values())
    assert choices <= 2048
    return choices


def main():
    records = tuple(cases())
    assert records == tuple(cases()) and len(records) == 8
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    outputs = sorted((s for s in ast.walk(module) if isinstance(s, ast.Yield)),
                     key=lambda s: s.lineno)
    assert len(outputs) == len(records)
    seen = set()
    for record, output in zip(records, outputs):
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        identifier(label)
        assert label.islower() and len(label) <= 16 and label not in seen
        seen.add(label)
        assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
        assert isinstance(output.value, ast.Tuple)
        tag, literal, bindings, direct = output.value.elts
        assert isinstance(tag, ast.Constant) and tag.value == label
        assert isinstance(literal, ast.Constant) and literal.value == source
        assert isinstance(bindings, ast.Dict)
        assert [k.value for k in bindings.keys] == [v.id for v in bindings.values] == list(data)
        statement, = ast.parse(source).body
        assert isinstance(statement, ast.Expr) and ast.dump(statement.value) == ast.dump(direct)
        choices = check_data(data)
        if label == "fanout":
            assert choices == 2048
        hand, terms = HAND[label]
        check_query(statement.value, data, terms)
        assert type(expected) is int and expected == hand, (label, expected, hand)
    assert seen == HAND.keys()
    print("All eight cases passed syntax, data, direction and hand checks.")


if __name__ == "__main__":
    main()
