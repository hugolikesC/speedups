"""Check the hand totals by examining every physical combination of rows."""

import ast
import builtins
from itertools import product
import keyword
import math
import operator
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
TEST = {
    ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
    ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne,
}
SWITCH = {
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE,
    ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
}
MATCHES = {
    "below": 4, "through": 8, "above": 8, "including": 10,
    "exact": 3, "others": 11, "bracket": 6, "missing": 0,
}


def field(node, names):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in names
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def term_count(node, names, depth=1):
    assert depth <= 32
    if isinstance(node, ast.Subscript):
        field(node, names)
        return 1
    assert isinstance(node, ast.BinOp) and type(node.op) in ARITH
    left = term_count(node.left, names, depth + 1)
    right = term_count(node.right, names, depth + 1)
    return left * right if isinstance(node.op, ast.Mult) else left + right


def validate(source, data, used):
    assert type(source) is str and len(source) <= 800
    assert re.fullmatch(r"[A-Za-z_ +*()<>=!\[\]0-3-]+", source)
    assert all(index in ("0", "1", "2", "3") for index in re.findall(r"\d+", source))
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp)
    assert type(data) is dict and 1 <= len(gen.generators) == len(data) <= 8
    names = set()
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(names))
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
            assert not keyword.iskeyword(name) and name not in used
            used.add(name)
        assert type(data[table]) is tuple and len(data[table]) <= 256
        for record in data[table]:
            assert type(record) is tuple and len(record) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in record)
        names.add(row)
        for pred in clause.ifs:
            assert isinstance(pred, ast.Compare) and len(pred.ops) == len(pred.comparators) == 1
            assert type(pred.ops[0]) in TEST
            a, b = field(pred.left, names), field(pred.comparators[0], names)
            assert a != b and row in (a, b)
    assert sum(1 for _ in ast.walk(gen.elt)) <= 95
    assert term_count(gen.elt, names) <= 64
    return gen


def value(node, rows):
    if isinstance(node, ast.Subscript):
        return rows[node.value.id][node.slice.value]
    return ARITH[type(node.op)](value(node.left, rows), value(node.right, rows))


def enumerate_terms(gen, data, flip=None):
    tables = [data[g.iter.id] for g in gen.generators]
    names = [g.target.id for g in gen.generators]
    predicates = [p for g in gen.generators for p in g.ifs]
    assert math.prod(map(len, tables)) * (1 + len(predicates)) < 100000
    for records in product(*tables):
        rows = dict(zip(names, records))
        for i, pred in enumerate(predicates):
            test = type(pred.ops[0])
            if i == flip:
                test = SWITCH[test]
            if not TEST[test](value(pred.left, rows), value(pred.comparators[0], rows)):
                break
        else:
            yield value(gen.elt, rows)


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8 and examples == cases()
    used = set(vars(builtins))
    answers = {}
    operators = set()
    for case in examples:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isprintable()
        assert label in MATCHES and label not in answers and type(expected) is int
        gen = validate(source, data, used)
        terms = list(enumerate_terms(gen, data))
        assert len(terms) == MATCHES[label] and sum(terms) == expected, label
        answers[label] = expected
        predicates = [p for g in gen.generators for p in g.ifs]
        operators.update(type(p.ops[0]) for p in predicates)
        if terms:
            for i in range(len(predicates)):
                assert sum(enumerate_terms(gen, data, flip=i)) != expected, (label, i)
        if label in ("below", "exact"):
            assert min(terms) < -(2**63) and max(terms) >= 2**63
    assert operators == set(TEST)
    assert answers["above"] == -(2**63) and answers["exact"] == 2**63 - 1
    assert answers["including"] < -(2**63) and answers["through"] >= 2**63
    assert answers["below"] == 22 and answers["others"] == 13


if __name__ == "__main__":
    check()
