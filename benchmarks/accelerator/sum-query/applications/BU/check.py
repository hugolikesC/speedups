"""Compare source trees and reconstruct passenger delays by service family."""

import ast
import builtins
import inspect
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("changeovers", "manifests", "carriages", "releases")


def field(node):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert type(node.slice) is ast.Constant and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node):
    if type(node) is ast.Subscript:
        return 1, 1, 1, {field(node)}
    if type(node) is ast.UnaryOp:
        assert type(node.op) is ast.USub and type(node.operand) is ast.Constant
        node = node.operand
    if type(node) is ast.Constant:
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, da, ta, va = arithmetic(node.left)
    b, db, tb, vb = arithmetic(node.right)
    return 1 + a + b, 1 + max(da, db), ta * tb if type(node.op) is ast.Mult else ta + tb, va | vb


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse(SOURCE)
    assert len(module.body) == 1 and type(module.body[0]) is ast.Expr
    query = module.body[0].value
    direct_body = ast.parse(inspect.getsource(direct)).body[0].body
    assert ast.dump(query) == ast.dump(direct_body[-1].value)
    assert type(query) is ast.Call and type(query.func) is ast.Name and query.func.id == "sum"
    assert not query.keywords and len(query.args) == 1
    gen = query.args[0]
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 4
    seen = set()
    for clause, name, op in zip(gen.generators, NAMES, (None, ast.Eq, ast.Eq, ast.Gt)):
        assert not clause.is_async and type(clause.iter) is type(clause.target) is ast.Name
        row = clause.target.id
        assert clause.iter.id == name and row not in seen and row not in NAMES
        for ident in (row, name):
            assert ident.isascii() and ident.isidentifier() and not ident.startswith("_")
            assert not keyword.iskeyword(ident) and not hasattr(builtins, ident)
        assert len(clause.ifs) == int(op is not None)
        if op:
            condition = clause.ifs[0]
            assert type(condition) is ast.Compare and len(condition.ops) == 1
            assert type(condition.ops[0]) is op and len(condition.comparators) == 1
            assert field(condition.left) == row and field(condition.comparators[0]) in seen
        seen.add(row)
    nodes, depth, terms, variables = arithmetic(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms == 6 and variables == seen


def validate(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n) and type(data) is dict
    assert set(data) == set(NAMES) and max(map(len, data.values())) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert {r[1] for r in data["changeovers"]} == {r[1] for r in data["manifests"]}
    assert {r[0] for r in data["manifests"]} == {r[0] for r in data["carriages"]}
    return data


def independent(data):
    riders = {}
    for ref, _, seated, standing in data["carriages"]:
        riders[ref] = riders.get(ref, 0) + seated + standing
    by_service = {}
    for ref, service, _, weight in data["manifests"]:
        by_service[service] = by_service.get(service, 0) + riders[ref] * weight
    total = 0
    for reset, service, slack, runs in data["changeovers"]:
        seconds = 0
        for _, _, delay, weight in data["releases"]:
            excess = max(0, delay - slack)
            if excess:
                seconds += weight * excess + weight * reset
        total += by_service[service] * seconds * runs
    return total


def main():
    check_source()
    for seed in (-2, 0, 1, 7, 43):
        for n in (1, 2, 3, 4, 5, 8, 9, 15, 16, 23):
            data = validate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == independent(data) and answer > 0

    # One second late triggers the reset. An exact tie does not.
    sample = {
        "changeovers": ((15, 9, 60, 2),),
        "manifests": ((12, 9, 2, 4), (13, 8, 1, 4)),
        "carriages": ((12, 0, 30, 0), (12, 1, 30, 0), (13, 0, 64, 10)),
        "releases": ((1, 2, 60, 99), (2, 2, 61, 3), (3, 2, 59, 7)),
    }
    assert direct(sample) == independent(sample) == 23_040
    sample["releases"] = ((0, 2, 60, 1),)
    assert direct(sample) == independent(sample) == 0
    validate(31, 8192)


if __name__ == "__main__":
    main()
