"""Validate the static query and independently account for individual loads."""

import ast
import builtins
from collections import Counter
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


TABLES = ("mixes", "cards", "trays", "runs")


def formula_shape(node, names):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in names
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    ln, ld, lt = formula_shape(node.left, names)
    rn, rd, rt = formula_shape(node.right, names)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return ln + rn + 1, max(ld, rd) + 1, terms


def syntax():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    decl, = [s for s in tree.body if isinstance(s, ast.Assign)]
    assert decl.targets[0].id == "SOURCE" and isinstance(decl.value, ast.Constant)
    source = workload.SOURCE
    assert source == decl.value.value and len(source) <= 800 and source.splitlines() == [source]
    function, = [s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    stmt, = ast.parse(source).body
    assert isinstance(stmt, ast.Expr) and isinstance(function.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(function.body[-1].value)
    assert stmt.value.func.id == "sum" and not stmt.value.keywords
    gen, = stmt.value.args
    assert isinstance(gen, ast.GeneratorExp)
    assert tuple(c.iter.id for c in gen.generators) == TABLES
    names = tuple(c.target.id for c in gen.generators)
    assert len(set(names + TABLES)) == 8
    for name in names + TABLES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    assert [len(c.ifs) for c in gen.generators] == [0, 1, 1, 1]
    assert [ast.unparse(c.ifs[0]) for c in gen.generators[1:]] == [
        "card[0] == lot[1]", "tray[0] == card[1]", "run[0] == tray[1]"
    ]
    nodes, depth, terms = formula_shape(gen.elt, names)
    assert nodes <= 64 and depth <= 16 and terms == 5


def account(data):
    total = 0
    for station, loads, extras, prime in data["runs"]:
        for form, room, cavities, stack in data["trays"]:
            if room != station:
                continue
            for family, mould, grams, loss in data["cards"]:
                if mould != form:
                    continue
                batter = prime
                for _ in range(loads):
                    batter += loss + extras * grams
                    for _ in range(stack):
                        batter += cavities * grams
                kilos, rest = divmod(batter, 1000)
                for _, kind, ratio, sample in data["mixes"]:
                    if family == kind:
                        dry_grams = sample + kilos * ratio
                        total += dry_grams * 1000 + rest * ratio
    return total


def catalogue(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == set(TABLES)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        rows = table if n <= 64 else (table[0], table[n // 2], table[-1])
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    if n <= 64:
        assert data == workload.generate(seed, n)
        if n >= 16:
            for a, b in zip(TABLES, TABLES[1:]):
                left = Counter(row[1] for row in data[a])
                right = Counter(row[0] for row in data[b])
                assert left.keys() == right.keys()
                assert any(left[k] >= 2 and right[k] >= 2 for k in left)
    return data


def main():
    syntax()
    sample = {"mixes": ((8, 2, 550, 12),), "cards": ((2, 7, 40, 10),),
              "trays": ((7, 5, 12, 2),), "runs": ((5, 3, 1, 70),)}
    # Each load uses 25 portions and loses 10 g. The trial uses 3,100 g of batter.
    assert workload.direct(sample) == account(sample) == 1_717_000
    repeated = {k: v * 2 for k, v in sample.items()}
    assert workload.direct(repeated) == account(repeated) == 16 * 1_717_000
    for name in TABLES[1:]:
        missing = sample.copy()
        missing[name] = ((99, *sample[name][0][1:]),)
        assert workload.direct(missing) == account(missing) == 0
    for seed in (-71, 0, 1, 13, 147, 10**24):
        for n in range(1, 11):
            data = catalogue(seed, n)
            actual = workload.direct(data)
            assert type(actual) is int and actual == account(data) and actual > 0
        for n in (16, 17, 35):
            catalogue(seed, n)
    catalogue(531, 8192)
    print("OK")


if __name__ == "__main__":
    main()
