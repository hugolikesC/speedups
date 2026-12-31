"""Structural validation and independent line-item accounting."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def shape(node):
    if isinstance(node, ast.Subscript):
        assert node.value.id in ("show", "rack") and type(node.slice.value) is int
        assert 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left, ld, lt = shape(node.left)
    right, rd, rt = shape(node.right)
    return left + right + 1, max(ld, rd) + 1, lt * rt if isinstance(node.op, ast.Mult) else lt + rt


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    expression = ast.parse(SOURCE).body[0].value
    returned = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression) == ast.dump(returned.value)
    assert expression.func.id == "sum" and not expression.keywords
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    first, second = generator.generators
    assert (first.target.id, first.iter.id) == ("show", "shows") and not first.ifs
    assert (second.target.id, second.iter.id) == ("rack", "racks")
    condition, = second.ifs
    assert len(condition.ops) == 1 and isinstance(condition.ops[0], ast.Lt)
    nodes, depth, terms = shape(generator.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def check_data(data, n):
    assert type(data) is dict and set(data) == {"shows", "racks"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n < 8192 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 < v <= 1000000 for v in row)


def invoices(data):
    total = 0
    for available, hire, delivery, wage in data["racks"]:
        trips = pack_days = minutes = 0
        for needed, performances, setup, patch in data["shows"]:
            if needed <= available:
                continue
            trips += 1
            for _ in range(available, needed):
                pack_days += performances
                pack_days += setup
                minutes += patch
        total += trips * delivery + pack_days * hire + minutes * wage
    return total


def main():
    check_source()
    # Equal capacity costs nothing. Two identical bookings each need
    # two extra packs at the smallest venue and pay one delivery each.
    example = {
        "shows": ((4, 1, 1, 10), (6, 2, 1, 15), (6, 2, 1, 15)),
        "racks": ((4, 2500, 5000, 100), (6, 3000, 9000, 125), (7, 3500, 8000, 95)),
    }
    assert invoices(example) == direct(example) == 46000
    for seed in (-981, -1, 0, 1, 2, 19, 7009, 2**63 + 27):
        for n in (1, 2, 3, 4, 7, 12, 16, 27):
            job = generate(seed, n)
            check_data(job, n)
            assert job == generate(seed, n)
            result = direct(job)
            assert type(result) is int and result == invoices(job)
            if n >= 2:
                assert result > 0
            if n >= 16:
                needs = [row[0] for row in job["shows"]]
                supply = [row[0] for row in job["racks"]]
                assert len(set(needs)) < n and len(set(supply)) < n
                assert sorted(needs)[-2] > sorted(supply)[1]
                assert min(needs) <= max(supply)
    check_data(generate(11, 8192), 8192)


if __name__ == "__main__":
    main()
