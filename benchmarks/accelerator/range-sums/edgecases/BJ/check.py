"""Independently recover bound coefficients and expression syntax from the AST."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    return (name.isascii() and name[0].isalpha() and name.isidentifier()
            and not keyword.iskeyword(name) and name not in ("sum", "range"))


def literal(node, text):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert node.value >= 0 and str(node.value) == ast.get_source_segment(text, node)
    return node.value


def collect(stop, text, indices, params, used):
    row = [0] * (len(indices) + 1)
    pending = [stop]
    while pending:
        term = pending.pop()
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            pending.extend((term.left, term.right))
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult):
            scale = literal(term.left, text)
            assert scale >= 1 and isinstance(term.right, ast.Name)
            row[indices.index(term.right.id) + 1] += scale
        elif isinstance(term, ast.Name) and term.id in indices:
            row[indices.index(term.id) + 1] += 1
        elif isinstance(term, ast.Name):
            used.add(term.id)
            row[0] += params[term.id]
        else:
            row[0] += literal(term, text)
    assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
    return tuple(row)


def describe(node, text, indices, params, used):
    # Return the exact tree, degree, node count and depth.
    if isinstance(node, ast.Name) and node.id in indices:
        return ("var", indices.index(node.id)), 1, 1, 1
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, d1, n1, h1 = describe(node.left, text, indices, params, used)
        right, d2, n2, h2 = describe(node.right, text, indices, params, used)
        degree = d1 + d2 if op == "*" else max(d1, d2)
        return (op, left, right), degree, n1 + n2 + 1, max(h1, h2) + 1
    if isinstance(node, ast.Name):
        used.add(node.id)
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        magnitude = literal(node.operand, text)
        assert ast.get_source_segment(text, node) == "-" + str(magnitude)
        value = -magnitude
    else:
        value = literal(node, text)
    assert abs(value) <= 1_000_000
    return value, 0, 1, 1


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable() and len(source) <= 800
    assert type(params) is dict
    assert all(type(k) is str and identifier(k) and type(v) is int for k, v in params.items())
    text = source.strip()
    (statement,) = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    (generator,) = call.args
    assert isinstance(generator, ast.GeneratorExp) and 1 <= len(generator.generators) <= 5
    bounds, indices, used = [], [], set()
    for clause in generator.generators:
        assert not clause.is_async and not clause.ifs
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert identifier(name) and name not in indices and name not in params
        loop = clause.iter
        assert isinstance(loop, ast.Call) and loop.func.id == "range" and not loop.keywords
        assert ast.get_source_segment(text, loop).count("(") == 1
        (stop,) = loop.args
        bounds.append(collect(stop, text, indices, params, used))
        indices.append(name)
    tree, degree, nodes, depth = describe(generator.elt, text, indices, params, used)
    assert degree + len(indices) <= 10 and nodes <= 63 and depth <= 24
    assert used == set(params)
    return tuple(bounds), tree


def compare(expected, actual):
    assert type(expected) is type(actual), (expected, actual)
    if type(actual) is tuple:
        assert len(expected) == len(actual)
        for a, b in zip(expected, actual):
            compare(a, b)
    else:
        assert type(actual) in (str, int) and expected == actual, (expected, actual)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, expected = example
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        compare(expected, reference(source, params))
    print("All eight syntax controls matched, including exact tuple and leaf types.")


if __name__ == "__main__":
    main()
