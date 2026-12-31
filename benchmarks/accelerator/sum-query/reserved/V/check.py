"""Check the query against explicit sets of individual bicycles and docks."""

import ast
import builtins
import inspect
import keyword
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = {"rides", "pickups", "bikeholds", "returns", "dockholds"}


def terms(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.slice, ast.Constant) and node.slice.value in range(4)
        return 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left, right = terms(node.left), terms(node.right)
    return left * right if isinstance(node.op, ast.Mult) else left + right


def check_source():
    assert SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    result = function.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)
    assert statement.value.func.id == "sum"
    body, = statement.value.args
    assert isinstance(body, ast.GeneratorExp) and len(body.generators) == 5
    assert {clause.iter.id for clause in body.generators} == NAMES
    variables = set()
    for clause in body.generators:
        name = clause.target.id
        assert name not in variables and name not in NAMES
        if variables:
            test, = clause.ifs
            op, = test.ops
            right, = test.comparators
            assert isinstance(op, ast.Eq)
            assert test.left.value.id == name and right.value.id in variables
        else:
            assert not clause.ifs
        variables.add(name)
    for name in variables | NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    assert len(list(ast.walk(body.elt))) <= 64 and terms(body.elt) <= 12


def check_schema(data, n):
    assert type(data) is dict and set(data) == NAMES
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 32 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)


def inventory(readings, ledger, returning):
    by_scan = {row[0]: row[1:] for row in ledger}
    assert len(by_scan) == len(readings)
    choices = {}
    for slot, scan, parked, capacity in readings:
        assert 0 <= parked <= capacity
        reserved, broken, day = by_scan.pop(scan)
        assert day > 0
        # Number the parked bikes first and empty docks after them. Remove
        # reservations from one end and maintenance holds from the other.
        labels = (list(range(parked, capacity)) if returning else list(range(parked)))
        assert reserved + broken <= len(labels)
        del labels[:reserved]
        for _ in range(broken):
            labels.pop()
        choices.setdefault(slot, set()).update((scan, label) for label in labels)
    assert not by_scan
    return choices


def explicit_count(data):
    bikes = inventory(data["pickups"], data["bikeholds"], False)
    docks = inventory(data["returns"], data["dockholds"], True)
    count = 0
    for start, end, requests, minutes in data["rides"]:
        assert requests > 0 and minutes > 0
        for _ in bikes[start]:
            for _ in docks[end]:
                count += requests
    return count


def main():
    check_source()
    example = {
        "rides": ((4, 7, 2, 13),),
        "pickups": ((4, 8, 5, 12),),
        "bikeholds": ((8, 2, 1, 1),),
        "returns": ((7, 21, 3, 8),),
        "dockholds": ((21, 1, 2, 1),),
    }
    assert direct(example) == explicit_count(example) == 8
    for seed in (-17, 0, 1, 7, 30, 51, 398, 4215, 12007, 99991):
        for n in range(1, 7):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_schema(data, n)
            result = direct(data)
            assert type(result) is int and result == explicit_count(data)
    medium = generate(37, 16)
    check_schema(medium, 16)
    assert medium != generate(38, 16)
    for column, readings in enumerate(("pickups", "returns")):
        demand = Counter(ride[column] for ride in medium["rides"])
        observations = Counter(row[0] for row in medium[readings])
        assert len(observations) > 1 and demand.keys() <= observations.keys()
        assert any(demand[k] >= 2 and observations[k] >= 2 for k in demand)
    check_schema(generate(122, 8192), 8192)


if __name__ == "__main__":
    main()
