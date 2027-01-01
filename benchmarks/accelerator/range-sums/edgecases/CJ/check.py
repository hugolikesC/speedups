"""Read only syntax trees. No input expression is run."""

import ast
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    assert type(name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
    assert not keyword.iskeyword(name) and name not in ("sum", "range")


def literal(node):
    assert isinstance(node, ast.Constant)
    assert type(node.value) is int and node.value >= 0
    return node.value


def stop_row(node, indices, params):
    # Addition is the only way to join terms. Walk the two children
    # separately and keep one slot for every earlier loop.
    row = [0] * (len(indices) + 1)
    todo = [node]
    while todo:
        term = todo.pop()
        if isinstance(term, ast.Constant):
            row[0] += literal(term)
        elif isinstance(term, ast.Name):
            if term.id in params:
                row[0] += params[term.id]
            else:
                row[indices.index(term.id) + 1] += 1
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            todo.extend((term.left, term.right))
        else:
            assert isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult)
            assert isinstance(term.right, ast.Name)
            multiple = literal(term.left)
            assert multiple > 0
            row[indices.index(term.right.id) + 1] += multiple
    assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
    return tuple(row)


def expression(node, indices, params, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name) and node.id in indices:
        return ("var", indices.index(node.id)), 1
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        a, da = expression(node.left, indices, params, depth + 1)
        b, db = expression(node.right, indices, params, depth + 1)
        degree = da + db if op == "*" else max(da, db)
        return (op, a, b), degree
    if isinstance(node, ast.Name):
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and depth < 24
        assert node.operand.col_offset == node.col_offset + 1
        value = -literal(node.operand)
    else:
        value = literal(node)
    assert abs(value) <= 1000000
    return value, 0


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    for key, value in params.items():
        identifier(key)
        assert type(value) is int
    text = source.strip()
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    assert 1 <= len(gen.generators) <= 5
    parts = re.split(r" +for +", text[:-1])
    assert len(parts) == len(gen.generators) + 1
    assert re.fullmatch(r"sum *\(.*", parts[0])
    rows, names = [], []
    for part, clause in zip(parts[1:], gen.generators):
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        identifier(name)
        assert name not in names and name not in params
        assert re.fullmatch(name + r" +in +range *\([^()]*\) *", part)
        assert isinstance(clause.iter, ast.Call) and clause.iter.func.id == "range"
        assert not clause.iter.keywords
        stop, = clause.iter.args
        rows.append(stop_row(stop, names, params))
        names.append(name)
    used = {n.id for n in ast.walk(gen) if isinstance(n, ast.Name)}
    assert set(params) == used - set(names) - {"range"}
    for node in ast.walk(gen):
        if isinstance(node, ast.Constant):
            assert ast.get_source_segment(text, node) == str(literal(node))
    assert sum(isinstance(n, ast.expr) for n in ast.walk(gen.elt)) <= 63
    tree, degree = expression(gen.elt, names, params)
    assert degree + len(names) <= 10
    return tuple(rows), tree


def compare(given, derived):
    assert type(given) is type(derived)
    if type(derived) is tuple:
        assert len(given) == len(derived)
        for item, expected in zip(given, derived):
            compare(item, expected)
    else:
        assert given == derived


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 4
        label, source, params, expected = entry
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in labels
        labels.add(label)
        compare(expected, reference(source, params))
    print("All eight syntax trees and bounds matched exactly.")


if __name__ == "__main__":
    main()
