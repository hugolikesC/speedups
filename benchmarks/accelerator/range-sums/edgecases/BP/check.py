"""Read fixed examples as syntax only and check the complete return values."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    assert type(name) is str and name.isascii() and name.isidentifier()
    assert name[0].isalpha() and not keyword.iskeyword(name)
    assert name not in ("sum", "range")


def decimal(node, text):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert node.value >= 0 and ast.get_source_segment(text, node) == str(node.value)
    return node.value


def bounds_row(stop, text, params, indices):
    row = [0] * (len(indices) + 1)

    def collect(term):
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            collect(term.left)
            collect(term.right)
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult):
            scale = decimal(term.left, text)
            assert scale > 0 and isinstance(term.right, ast.Name)
            row[1 + indices[term.right.id]] += scale
        elif isinstance(term, ast.Name):
            if term.id in indices:
                row[1 + indices[term.id]] += 1
            else:
                row[0] += params[term.id]
        else:
            row[0] += decimal(term, text)

    collect(stop)
    assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
    return tuple(row)


def expression(node, text, params, indices):
    # Return the structural tree, node count, depth and degree bound.
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, n, h, p = expression(node.left, text, params, indices)
        right, m, k, q = expression(node.right, text, params, indices)
        degree = p + q if op == "*" else max(p, q)
        return (op, left, right), n + m + 1, max(h, k) + 1, degree
    if isinstance(node, ast.Name):
        if node.id in indices:
            return ("var", indices[node.id]), 1, 1, 1
        leaf = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        number = decimal(node.operand, text)
        assert ast.get_source_segment(text, node) == "-" + str(number)
        leaf = -number
    else:
        leaf = decimal(node, text)
    assert abs(leaf) <= 1_000_000
    return leaf, 1, 1, 0


def reference(source, params):
    text = source.strip()
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    size = len(gen.generators)
    assert 1 <= size <= 5
    assert source.count(" for ") == source.count(" in ") == size
    indices = {}
    rows = []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        identifier(name)
        assert name not in indices and name not in params
        bound = clause.iter
        assert isinstance(bound, ast.Call) and bound.func.id == "range" and not bound.keywords
        raw = ast.get_source_segment(text, bound)
        assert raw.count("(") == raw.count(")") == 1
        stop, = bound.args
        rows.append(bounds_row(stop, text, params, indices))
        indices[name] = len(indices)
    names = [node.id for node in ast.walk(gen) if isinstance(node, ast.Name)]
    assert set(names) - set(indices) - {"range"} == set(params)
    tree, nodes, depth, degree = expression(gen.elt, text, params, indices)
    assert nodes <= 63 and depth <= 24 and degree + size <= 10
    return (tuple(rows), tree), any(names.count(name) > 1 for name in params)


def same_types_and_values(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(actual) is tuple:
        return len(actual) == len(expected) and all(
            same_types_and_values(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels, sizes = set(), set()
    repeats = 0
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, expected = example
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 40 and label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800 and "#" not in source
        assert type(params) is dict
        for name, value in params.items():
            identifier(name)
            assert type(value) is int
        answer, repeated = reference(source, params)
        assert same_types_and_values(answer, expected), (label, answer, expected)
        sizes.add(len(answer[0]))
        repeats += repeated
    assert sizes == {1, 2, 3, 4, 5} and repeats >= 3
    print(f"All eight syntax checks passed. {repeats} cases repeat parameters.")


if __name__ == "__main__":
    main()
