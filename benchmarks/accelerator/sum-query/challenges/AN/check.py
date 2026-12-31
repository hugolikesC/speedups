"""Check static expressions, their handwritten counterparts and known totals."""

import ast
import builtins
from collections import Counter
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Each pair gives the term count before cancellation and an independent total.
HAND = {
    "squares": (1, 27),
    "differences": (4, 36 + 36 + 4 + 4),
    "weighted": (1, 4 - 4 + 48 - 3),
    "identity": (6, 0),
    "offset": (8, -8 + 8 + 1 - 27),
    "determinants": (4, 0 + 4 + 4 + 196 + 4),
    "sixfold": (64, 2 * (10**12 - 1)**3 - 1 + 27),
    "empty": (6, 0),
}


def valid_name(name):
    assert type(name) is str and name.isascii() and name.isidentifier()
    assert not name.startswith("_") and not keyword.iskeyword(name)
    assert name not in vars(builtins)


def arithmetic(node, row, references, depth=1):
    assert depth <= 16
    if isinstance(node, ast.BinOp):
        assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
        ln, lt = arithmetic(node.left, row, references, depth + 1)
        rn, rt = arithmetic(node.right, row, references, depth + 1)
        return 1 + ln + rn, lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id == row
        assert isinstance(node.slice, ast.Constant)
        index = node.slice.value
        assert type(index) is int and 0 <= index <= 3
        references[index] += 1
    else:
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant)
        assert type(node.value) is int and 0 <= node.value <= 1000000
    return 1, 1


def handwritten():
    text = Path(__file__).with_name("stress.py").read_text(encoding="utf8")
    statements = {}
    for node in ast.walk(ast.parse(text)):
        if not isinstance(node, ast.Yield):
            continue
        assert isinstance(node.value, ast.Tuple)
        label, literal, data, direct = node.value.elts
        assert isinstance(label, ast.Constant) and label.value not in statements
        assert isinstance(literal, ast.Constant) and type(literal.value) is str
        assert isinstance(data, ast.Dict) and len(data.keys) == 1
        assert isinstance(data.keys[0], ast.Constant) and isinstance(data.values[0], ast.Name)
        assert data.keys[0].value == data.values[0].id
        statements[label.value] = literal.value, data.keys[0].value, direct
    return statements


def validate(item, statements):
    assert type(item) is tuple and len(item) == 4
    label, source, data, expected = item
    valid_name(label)
    assert label.isalpha() and label.islower() and len(label) <= 16
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    literal, name, direct = statements[label]
    assert literal == source
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    clause, = gen.generators
    assert not clause.ifs and not clause.is_async
    assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
    row = clause.target.id
    valid_name(row)
    valid_name(name)
    assert row != name and clause.iter.id == name
    assert type(data) is dict and tuple(data) == (name,)
    table = data[name]
    assert type(table) is tuple and max(1, len(table)) <= 2048
    for record in table:
        assert type(record) is tuple and len(record) == 4
        assert all(type(value) is int and abs(value) <= 1000000 for value in record)
    refs = Counter()
    nodes, terms = arithmetic(gen.elt, row, refs)
    assert nodes <= 64 and terms <= 64 and max(refs.values()) >= 2
    assert type(expected) is int and (terms, expected) == HAND[label], (label, terms, expected)


def main():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    statements = handwritten()
    assert statements.keys() == HAND.keys() == {item[0] for item in items}
    assert len({item[1] for item in items}) == 8
    for item in items:
        validate(item, statements)
    print("All eight single-table expressions and independent totals passed.")


if __name__ == "__main__":
    main()
