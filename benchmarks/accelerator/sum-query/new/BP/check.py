"""Validate the submitted expression and check it with separate edge readings."""

import ast
import builtins
import keyword
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def field(node, names):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert node.value.id in names and type(node.slice) is ast.Constant
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def dimensions(node, names, used):
    if type(node) is ast.Subscript:
        used.add(field(node, names))
        return 1, 1, 1
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Mult)
    n, d, w = dimensions(node.left, names, used)
    m, e, v = dimensions(node.right, names, used)
    return n + m + 1, max(d, e) + 1, w * v if type(node.op) is ast.Mult else w + v


def syntax():
    source = workload.SOURCE
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    query = ast.parse(source, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct = next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert type(direct.body[-1]) is ast.Return
    assert ast.dump(query) == ast.dump(direct.body[-1].value)
    assert type(query) is ast.Call and type(query.func) is ast.Name and query.func.id == "sum"
    assert len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 3
    names, rows, tables = set(), set(), set()
    for i, clause in enumerate(gen.generators):
        assert not clause.is_async and type(clause.target) is type(clause.iter) is ast.Name
        var, table = clause.target.id, clause.iter.id
        for name in (var, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
        if i:
            assert len(clause.ifs) == 1
            cond = clause.ifs[0]
            assert type(cond) is ast.Compare and len(cond.ops) == len(cond.comparators) == 1
            assert type(cond.ops[0]) is (ast.GtE if i == 1 else ast.NotEq)
            field(cond.left, {var})
            field(cond.comparators[0], rows)
        else:
            assert not clause.ifs
        rows.add(var)
        tables.add(table)
    used = set()
    size, depth, terms = dimensions(gen.elt, rows, used)
    assert size <= 64 and depth <= 16 and terms == 9 and used == rows
    return tables


def readings(data):
    # Add an arbitrary common baseline to both sides. It must cancel out.
    total = count = 0
    for circuit, contribution, bars, _ in data["fills"]:
        for span, offset, dimmer, _ in data["spots"]:
            if dimmer == circuit:
                continue
            for width, bias, hours, _ in data["displays"]:
                if width > span:
                    continue
                left = 50 + max(0, bias)
                right = 50 + max(0, -bias) - offset
                for _ in range(bars):
                    left += contribution
                total += hours * (left - right)**2
                count += 1
    assert count > 0
    return total


def verify(seed, n, names):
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
        assert sum(d[0] <= 60 for d in data["displays"]) >= 2
        assert sum(s[0] >= 60 and s[2] == 0 for s in data["spots"]) >= 2
        assert sum(f[0] != 0 for f in data["fills"]) >= 2
    if n <= 24:
        answer = workload.direct(data)
        assert type(answer) is int and answer == readings(data)


def check():
    names = syntax()
    for seed in (0, 2, 11, 23, 59, 101):
        for n in (1, 2, 3, 5, 7, 12, 16, 24):
            verify(seed, n, names)
    verify(29, 8192, names)
    # At exactly the case width the spot qualifies. One compatible bank
    # cancels the offset, the other leaves four lux for ten hours.
    case = {"displays": ((60, 2, 10, 0),),
            "spots": ((60, -8, 1, 0), (59, -12, 2, 1)),
            "fills": ((1, 4, 2, 0), (2, 3, 2, 1), (3, 5, 2, 2))}
    assert workload.direct(case) == readings(case) == 160


if __name__ == "__main__":
    check()
