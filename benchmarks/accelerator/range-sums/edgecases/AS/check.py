"""Read only the restricted arithmetic syntax and compare immutable shapes."""

import ast
import keyword
import sys
from os.path import dirname

sys.path.insert(0, dirname(__file__))
from stress import cases


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}


def identifier(s):
    return (type(s) is str and s.isascii() and s.isidentifier() and s[0].isalpha()
            and not keyword.iskeyword(s) and s not in {"sum", "range"})


def one_argument(call, name):
    assert type(call) is ast.Call and type(call.func) is ast.Name
    assert call.func.id == name and len(call.args) == 1 and not call.keywords
    return call.args[0]


def summands(node):
    if type(node) is ast.BinOp and type(node.op) is ast.Add:
        yield from summands(node.left)
        yield from summands(node.right)
    else:
        yield node


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and "#" not in source
    assert type(params) is dict
    assert all(identifier(k) and type(v) is int for k, v in params.items())
    text = source.strip(" ")
    statement, = ast.parse(text).body
    assert type(statement) is ast.Expr
    gen = one_argument(statement.value, "sum")
    assert type(gen) is ast.GeneratorExp and 1 <= len(gen.generators) <= 5
    indices, used, seen = {}, set(), set()
    bounds = []

    def number(node, limit):
        assert type(node) is ast.Constant and type(node.value) is int
        assert 0 <= node.value <= limit
        assert text[node.col_offset:node.end_col_offset] == str(node.value)
        return node.value

    for loop in gen.generators:
        assert not loop.is_async and not loop.ifs and type(loop.target) is ast.Name
        var = loop.target.id
        assert identifier(var) and var not in indices and var not in params
        before = text[:loop.target.col_offset]
        between = text[loop.target.end_col_offset:loop.iter.col_offset]
        assert before.endswith(" ") and before.rstrip().endswith(" for")
        assert between.startswith(" ") and between.endswith(" ") and between.strip() == "in"
        stop = one_argument(loop.iter, "range")
        raw = text[loop.iter.func.end_col_offset:loop.iter.end_col_offset].strip()
        assert raw.count("(") == raw.count(")") == 1 and "," not in raw
        row = [0] * (1 + len(indices))
        for term in summands(stop):
            if type(term) is ast.Constant:
                row[0] += number(term, 10**15)
                continue
            if type(term) is ast.Name and term.id in params:
                assert params[term.id] >= 0
                used.add(term.id)
                row[0] += params[term.id]
                continue
            factor = 1
            if type(term) is ast.BinOp:
                assert type(term.op) is ast.Mult
                factor = number(term.left, 8)
                assert factor > 0
                term = term.right
            assert type(term) is ast.Name and term.id in indices
            seen.add(term.id)
            row[1 + indices[term.id]] += factor
        assert row[0] <= 10**15 and all(v <= 8 for v in row[1:])
        bounds.append(tuple(row))
        indices[var] = len(indices)

    def read(node):
        if type(node) is ast.Name:
            if node.id in indices:
                seen.add(node.id)
                return ("var", indices[node.id]), 1, 1, 1
            assert node.id in params and abs(params[node.id]) <= 10**6
            used.add(node.id)
            return params[node.id], 1, 1, 0
        if type(node) is ast.Constant:
            return number(node, 10**6), 1, 1, 0
        if type(node) is ast.UnaryOp:
            assert type(node.op) is ast.USub
            value = number(node.operand, 10**6)
            assert text[node.col_offset:node.end_col_offset] == "-" + str(value)
            return -value, 1, 1, 0
        assert type(node) is ast.BinOp and type(node.op) in OPS
        op = OPS[type(node.op)]
        left, nl, hl, dl = read(node.left)
        right, nr, hr, dr = read(node.right)
        degree = dl + dr if op == "*" else max(dl, dr)
        return (op, left, right), 1 + nl + nr, 1 + max(hl, hr), degree

    tree, nodes, depth, degree = read(gen.elt)
    assert nodes <= 63 and depth <= 24 and degree + len(indices) <= 10
    assert used == set(params)
    return (tuple(bounds), tree), set(indices) - seen, (nodes, depth, degree)


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is tuple:
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels, sources = set(), set()
    missing = 0
    maximal = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        actual, unused, shape = reference(source, params)
        assert exact(actual, expected), (label, actual, expected)
        missing += bool(unused)
        maximal |= shape == (63, 24, 9)
    assert missing >= 3 and maximal
    print("All eight cases passed exact structural checks.")


if __name__ == "__main__":
    check()
