"""Validate the query and count individual job, worker and device options."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in names
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub))
    left, lh, lt = arithmetic(node.left, names)
    right, rh, rt = arithmetic(node.right, names)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return left + right + 1, max(lh, rh) + 1, terms


def check_syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result = function.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)

    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 3
    names = set()
    tables = set()
    for i, clause in enumerate(generator.generators):
        assert not clause.is_async and len(clause.ifs) == int(i > 0)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for word in (row, table):
            assert word.isidentifier() and word[0].isalpha()
            assert not keyword.iskeyword(word) and not keyword.issoftkeyword(word)
            assert not hasattr(builtins, word) and word not in names | tables
        if i:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            assert test.left.value.id == row and test.comparators[0].value.id in names
            arithmetic(test.left, {row})
            arithmetic(test.comparators[0], names)
        names.add(row)
        tables.add(table)
    nodes, height, terms = arithmetic(generator.elt, names)
    assert nodes <= 64 and height <= 16 and terms == 8
    return tables


def check_data(seed, n, tables):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == tables
    assert data == generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
            assert 0 <= row[3] <= row[2]
    sites = (n + 3) // 4
    assert all(1 <= fmt <= 6 and 0 <= site < sites for fmt, site, _, _ in data["pools"])
    assert all(0 <= site < sites for _, site, _, _ in data["banks"])
    assert all(1 <= fmt <= 6 for _, fmt, _, _ in data["batches"])
    return data


def individual_routes(data):
    # Expand the inventory into physical units. Matching values still identify
    # separate jobs, workers and printers through their list positions.
    waiting = [fmt for _, fmt, total, held in data["batches"] for _ in range(held, total)]
    free = [(fmt, site) for fmt, site, total, busy in data["pools"] for _ in range(busy, total)]
    online = [site for _, site, total, down in data["banks"] for _ in range(down, total)]
    count = 0
    for job in waiting:
        for accepted, destination in free:
            if job == accepted:
                count += online.count(destination)
    return count


def main():
    tables = check_syntax()
    trials = 0
    for seed in (-37, 0, 1, 2, 39, 809, 7331):
        for n in (1, 2, 3, 4, 5, 7, 10, 13, 16, 19):
            data = check_data(seed, n, tables)
            actual = direct(data)
            assert type(actual) is int and actual > 0
            assert actual == individual_routes(data), (seed, n)
            if n >= 16:
                assert sum(f == 1 and w > b for f, _, w, b in data["pools"]) >= 2
                assert sum(s == 0 and w > b for _, s, w, b in data["pools"]) >= 2
                assert sum(f == 1 and j > h for _, f, j, h in data["batches"]) >= 2
                assert sum(s == 0 and p > d for _, s, p, d in data["banks"]) >= 2
            trials += 1
    # Two separate pools can both handle two released jobs. Each has one
    # available worker and can reach three online printers at the same site.
    example = {
        "pools": ((1, 3, 4, 3), (1, 3, 4, 3), (4, 2, 3, 3)),
        "banks": ((1, 3, 2, 1), (2, 3, 2, 0), (3, 2, 7, 0)),
        "batches": ((1, 1, 3, 1), (2, 1, 4, 4), (3, 4, 1, 0)),
    }
    assert direct(example) == individual_routes(example) == 12
    assert generate(1, 12) != generate(2, 12)
    for n in (113, 512, 8192):
        check_data(147, n, tables)
    print(f"Verified {trials} tiny queries, the hand example and generation checks")


if __name__ == "__main__":
    main()
