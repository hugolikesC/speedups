"""Independently recover every affine row from numeric syntax-tree walks."""

import ast
import builtins
import keyword
import operator
import re
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def has_variable(node, names, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return has_variable(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and type(node.op) in OPS
    left = has_variable(node.left, names, depth + 1)
    right = has_variable(node.right, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and left and right)
    return left or right


def validate(source, names):
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name)
        assert not (keyword.iskeyword(name) or keyword.issoftkeyword(name) or hasattr(builtins, name))
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    assert all(line and not line.startswith(" ") for line in source.split("\n"))
    tree = ast.parse(source)
    assert 1 <= len(tree.body) == len(source.split("\n")) <= 12
    assert len(list(ast.walk(tree))) <= 200
    for line in tree.body:
        if isinstance(line, ast.AugAssign):
            assert type(line.op) in OPS and isinstance(line.target, ast.Name)
            assert line.target.id in names
            exprs = [line.value]
        else:
            assert isinstance(line, ast.Assign) and len(line.targets) == 1
            target = line.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(line.value, ast.Tuple)
                exprs = line.value.elts
                assert 2 <= len(target.elts) == len(exprs) <= 10
                assert all(isinstance(t, ast.Name) and t.id in names for t in target.elts)
                assert len({t.id for t in target.elts}) == len(exprs)
            else:
                assert isinstance(target, ast.Name) and target.id in names
                exprs = [line.value]
        for expr in exprs:
            assert len(list(ast.walk(expr))) <= 48
            variable = has_variable(expr, names)
            if isinstance(line, ast.AugAssign) and isinstance(line.op, ast.Mult):
                assert not variable
    return tree.body


def number(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return OPS[type(node.op)](number(node.left, values), number(node.right, values))


def trace(body, names, vector, fault=None):
    values = dict(zip(names, vector))
    read = values.copy() if fault == "stale" else values
    for line in body:
        if isinstance(line, ast.AugAssign):
            key = line.target.id
            values[key] = OPS[type(line.op)](values[key], number(line.value, read))
        elif isinstance(line.targets[0], ast.Tuple):
            pairs = zip(line.targets[0].elts, line.value.elts)
            if fault == "sequential":
                for target, expr in pairs:
                    values[target.id] = number(expr, read)
            else:
                values.update({target.id: number(expr, read) for target, expr in pairs})
        else:
            values[line.targets[0].id] = number(line.value, read)
        yield tuple(values[name] for name in names)


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = set()
    rng = Random(5417)
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, source, names, expected = case
        assert re.fullmatch("[a-z]{1,40}", label) and label not in labels
        labels.add(label)
        body = validate(source, names)
        d = len(names)
        assert type(expected) is tuple and len(expected) == d
        for row in expected:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int for x in row)

        basis = [tuple(int(i == j) for j in range(d)) for i in range(d)]
        probes = [tuple(rng.randint(-16, 16) for _ in names) for _ in range(32)]
        assert len(set(probes)) >= 20
        vectors = [(0,) * d] + basis + probes
        traces = [trace(body, names, v) for v in vectors]
        for line, observed in enumerate(zip(*traces), 1):
            offset = observed[0]
            columns = observed[1:d+1]
            matrix = tuple(tuple(col[i] - offset[i] for col in columns) + (offset[i],)
                           for i in range(d))
            assert all(abs(x) <= 1_000_000 for row in matrix for x in row), (label, line)
            for probe, reference in zip(probes, observed[d+1:]):
                predicted = tuple(row[-1] + sum(a*x for a, x in zip(row, probe))
                                  for row in matrix)
                assert predicted == reference, (label, line, probe)
        assert matrix == expected, (label, matrix, expected)
        # Each block must independently distinguish both wrong read policies.
        for fault in ("sequential", "stale"):
            assert any(tuple(trace(body, names, v, fault))[-1] != column
                       for v, column in zip(basis + [(0,) * d], zip(*expected))), (label, fault)
    print("Verified eight blocks, 32 signed probes each and both faulty readers per block.")


if __name__ == "__main__":
    main()
