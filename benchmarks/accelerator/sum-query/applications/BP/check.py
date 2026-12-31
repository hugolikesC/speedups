"""Check the literal query and independently price small lighting catalogs."""

import ast
import builtins
import keyword
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def field(node, valid):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert node.value.id in valid and type(node.slice) is ast.Constant
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, names, used):
    if type(node) is ast.Subscript:
        used.add(field(node, names))
        return 1, 1, 1
    if type(node) is ast.Constant:
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, d, w = arithmetic(node.left, names, used)
    b, e, v = arithmetic(node.right, names, used)
    return 1 + a + b, 1 + max(d, e), w * v if type(node.op) is ast.Mult else w + v


def syntax():
    source = workload.SOURCE
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    parsed = ast.parse(source, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct = next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(direct.body[-1].value) == ast.dump(parsed)
    assert type(parsed) is ast.Call and type(parsed.func) is ast.Name
    assert parsed.func.id == "sum" and len(parsed.args) == 1 and not parsed.keywords
    gen = parsed.args[0]
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 3
    variables, tables, ops = set(), set(), set()
    for i, clause in enumerate(gen.generators):
        assert not clause.is_async and type(clause.target) is type(clause.iter) is ast.Name
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in variables | tables
        assert row != table
        assert len(clause.ifs) == (0 if i == 0 else 1)
        for condition in clause.ifs:
            assert type(condition) is ast.Compare
            assert len(condition.ops) == len(condition.comparators) == 1
            ops.add(type(condition.ops[0]))
            field(condition.left, {row})
            field(condition.comparators[0], variables)
        variables.add(row)
        tables.add(table)
    assert ops == {ast.Gt, ast.Eq}
    used = set()
    nodes, depth, terms = arithmetic(gen.elt, variables, used)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and used == variables
    return tables


def itemized(data):
    budgets = outlays = watt_hours = matches = 0
    for mount, fee, minutes, rate in data["bids"]:
        for lumens, watts, price, fitting in data["panels"]:
            if fitting != mount:
                continue
            for count, existing, hours, budget in data["rooms"]:
                if lumens <= existing:
                    continue
                matches += 1
                budgets += budget
                outlays += fee + price * count + rate * (minutes * count)
                watt_hours += hours * (count * watts)
    assert matches > 0
    return budgets * 1000 - outlays * 1000 - watt_hours * 23


def validate(seed, n, names):
    data = workload.generate(seed, n)
    assert type(data) is dict and data.keys() == names
    assert data == workload.generate(seed, n)
    assert max(map(len, data.values())) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    if n >= 16:
        # At least two low-output rooms, brighter panels and bids share options.
        assert sum(r[1] == 1800 for r in data["rooms"]) >= 2
        assert sum(p[0] > 1800 and p[3] == 0 for p in data["panels"]) >= 2
        assert sum(b[0] == 0 for b in data["bids"]) >= 2
    if n <= 21:
        answer = workload.direct(data)
        assert type(answer) is int and answer == itemized(data)


def check():
    names = syntax()
    for seed in (0, 1, 2, 19, 89, 333):
        for n in (1, 2, 3, 5, 7, 11, 16, 21):
            validate(seed, n, names)
    validate(17, 8192, names)

    # The first panel is equally bright, the third has no compatible bid.
    data = {"rooms": ((2, 3000, 1000, 20000),),
            "panels": ((3000, 20, 4500, 0), (3001, 30, 5000, 0), (4000, 50, 3000, 1)),
            "bids": ((0, 1000, 10, 100), (2, 900, 10, 90))}
    assert workload.direct(data) == itemized(data) == 5_620_000


if __name__ == "__main__":
    check()
    print("Syntax, 48 tiny catalogs, the brightness boundary and generation passed.")
