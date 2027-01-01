"""Read the fixed cases with a restricted syntax-tree visitor."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def bound(node, earlier, params):
    row = [0] * (len(earlier) + 1)

    def collect(term):
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            collect(term.left)
            collect(term.right)
        elif isinstance(term, ast.Constant):
            assert type(term.value) is int and term.value >= 0
            row[0] += term.value
        elif isinstance(term, ast.Name) and term.id in params:
            row[0] += params[term.id]
        elif isinstance(term, ast.Name):
            row[1 + earlier.index(term.id)] += 1
        else:
            assert isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult)
            assert isinstance(term.left, ast.Constant) and isinstance(term.right, ast.Name)
            assert type(term.left.value) is int and 1 <= term.left.value <= 8
            row[1 + earlier.index(term.right.id)] += term.left.value

    collect(node)
    assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
    return tuple(row)


def expression(node, indices, params, text, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name):
        if node.id in params:
            assert abs(params[node.id]) <= 1_000_000
            return params[node.id], 0
        return ("var", indices.index(node.id)), 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        literal = node.operand.value
        assert type(literal) is int and 0 <= literal <= 1_000_000
        assert ast.get_source_segment(text, node) == "-" + str(literal)
        return -literal, 0
    assert isinstance(node, ast.BinOp)
    symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, dl = expression(node.left, indices, params, text, depth + 1)
    right, dr = expression(node.right, indices, params, text, depth + 1)
    degree = dl + dr if symbol == "*" else max(dl, dr)
    return (symbol, left, right), degree


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable() and len(source) <= 800
    assert type(params) is dict and all(type(v) is int for v in params.values())
    text = source.strip()
    module = ast.parse(text)
    assert len(module.body) == 1 and isinstance(module.body[0], ast.Expr)
    call = module.body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 5
    assert len(list(ast.walk(query.elt))) <= 63
    names, rows = [], []
    for clause in query.generators:
        assert isinstance(clause.target, ast.Name) and not clause.is_async and not clause.ifs
        name = clause.target.id
        assert name not in names and name not in params and name[0].isalpha()
        iterator = clause.iter
        assert isinstance(iterator, ast.Call) and iterator.func.id == "range" and not iterator.keywords
        assert ast.get_source_segment(text, iterator).count("(") == 1
        stop, = iterator.args
        rows.append(bound(stop, names, params))
        names.append(name)
    used = {n.id for n in ast.walk(query) if isinstance(n, ast.Name)} - {"range"}
    assert set(params) == used - set(names)
    assert all(n[0].isalpha() and n not in ("range", "sum") for n in used)
    tree, degree = expression(query.elt, names, params, text)
    assert degree + len(names) <= 10
    return tuple(rows), tree


def exactly(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(exactly(x, y) for x, y in zip(got, want))
    return got == want


if __name__ == "__main__":
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert label.isascii() and label.isalpha() and label.islower() and label not in labels
        labels.add(label)
        result = reference(source, params)
        assert exactly(result, expected), (label, result, expected)
    print("All eight bound tuples and expression trees matched exactly.")
