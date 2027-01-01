"""Check syntax, limits and exact immutable answers without running any sum."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(source, params):
    assert type(source) is str and 1 <= len(source) <= 800
    assert source.isascii() and source.isprintable()
    assert type(params) is dict and all(type(v) is int for v in params.values())
    text = source.strip()
    program = ast.parse(text)
    assert len(program.body) == 1 and isinstance(program.body[0], ast.Expr)
    indices = {}
    used = set()

    def segment(node):
        return text[node.col_offset:node.end_col_offset]

    def argument(node, name):
        assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        assert node.func.id == name and len(node.args) == 1 and not node.keywords
        return node.args[0]

    def decimal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert segment(node).isdecimal() and segment(node) == str(node.value)
        return node.value

    def parameter(name):
        assert name in params
        used.add(name)
        return params[name]

    def add_term(node, row):
        if isinstance(node, ast.Constant):
            row[0] += decimal(node)
        elif isinstance(node, ast.Name):
            if node.id in indices:
                row[1 + indices[node.id]] += 1
            else:
                row[0] += parameter(node.id)
        else:
            assert isinstance(node, ast.BinOp)
            if isinstance(node.op, ast.Add):
                add_term(node.left, row)
                add_term(node.right, row)
            else:
                assert isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Name)
                scale = decimal(node.left)
                assert scale > 0
                row[1 + indices[node.right.id]] += scale

    generator = argument(program.body[0].value, "sum")
    assert isinstance(generator, ast.GeneratorExp)
    count = len(generator.generators)
    assert 1 <= count <= 5 and text.count(" for ") == text.count(" in ") == count
    bounds = []
    for i, clause in enumerate(generator.generators):
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in indices and name not in params
        stop = argument(clause.iter, "range")
        call = segment(clause.iter)
        assert call.count("(") == call.count(")") == 1
        row = [0] * (i + 1)
        add_term(stop, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        bounds.append(tuple(row))
        indices[name] = i

    def expression(node):
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            left, nl, dl, kl = expression(node.left)
            right, nr, dr, kr = expression(node.right)
            degree = kl + kr if op == "*" else max(kl, kr)
            return (op, left, right), nl + nr + 1, max(dl, dr) + 1, degree
        if isinstance(node, ast.Name):
            if node.id in indices:
                return ("var", indices[node.id]), 1, 1, 1
            value = parameter(node.id)
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            value = -decimal(node.operand)
            assert segment(node) == "-" + segment(node.operand)
        else:
            value = decimal(node)
        assert abs(value) <= 1000000
        return value, 1, 1, 0

    tree, nodes, depth, degree = expression(generator.elt)
    assert nodes <= 63 and depth <= 24 and degree + count <= 10
    assert used == set(params)
    for name in (*indices, *params):
        assert type(name) is str and name[0].isalpha() and name.isidentifier()
        assert name not in ("sum", "range")
    return (tuple(bounds), tree), (nodes, depth, degree + count)


def same(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert got == expected


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels = set()
    sizes = {}
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        answer, sizes[label] = reference(source, params)
        same(expected, answer)
        if label == "prefix":
            assert len(source) == 800
    assert sizes["chain"][:2] == (63, 24)
    assert sizes["columns"][2] == 10
    print("All eight syntax trees and bound tables matched.")


if __name__ == "__main__":
    main()
