"""Validate the static sum and price small order batches independently."""

import ast
import builtins
from collections import Counter
from keyword import iskeyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("orders", "drafts", "yarns", "finishes", "looms")


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    return node.value.id, index


def arithmetic(node, used, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Subscript):
        used.add(field(node)[0])
        return 1, 1
    assert isinstance(node, ast.BinOp)
    assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    ln, lt = arithmetic(node.left, used, depth + 1)
    rn, rt = arithmetic(node.right, used, depth + 1)
    return ln + rn + 1, lt * rt if isinstance(node.op, ast.Mult) else lt + rt


def syntax():
    source = Path(__file__).with_name("workload.py").read_text(encoding="utf8")
    module = ast.parse(source)
    stored, = [s.value for s in module.body if isinstance(s, ast.Assign)
               and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(stored, ast.Constant) and stored.value == SOURCE
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    stmt, = ast.parse(SOURCE).body
    assert isinstance(stmt, ast.Expr) and isinstance(fn.body[-1], ast.Return)
    assert ast.dump(stmt.value) == ast.dump(fn.body[-1].value)
    call = stmt.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == len(TABLES)
    variables = set()
    comparisons = []
    for table, clause in zip(TABLES, gen.generators):
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        assert isinstance(clause.target, ast.Name) and not clause.is_async
        name = clause.target.id
        for key in (table, name):
            assert key.isascii() and key.isidentifier() and key[0].isalpha()
            assert key not in vars(builtins) and not iskeyword(key)
        assert name not in variables and name not in TABLES
        assert len(clause.ifs) == int(bool(variables))
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            x, y = field(test.left), field(test.comparators[0])
            assert x[0] != y[0] and {x[0], y[0]} - variables == {name}
            comparisons.append(type(test.ops[0]))
        variables.add(name)
    used = set()
    nodes, terms = arithmetic(gen.elt, used)
    assert used == variables and nodes <= 64 and terms == 7
    assert comparisons == [ast.Eq, ast.Eq, ast.Eq, ast.Lt]


def schema(data, n):
    assert type(data) is dict and tuple(data) == TABLES
    for key, rows in data.items():
        assert type(key) is str and type(rows) is tuple and len(rows) == n
        sample = rows if n < 8192 else (rows[0], rows[n // 2], rows[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    if 16 <= n < 8192:
        demand = Counter(row[1] for row in data["drafts"])
        offers = Counter(row[1] for row in data["yarns"])
        assert any(demand[k] > 1 and offers[k] > 1 for k in demand)


def invoices(data):
    # For a fixed order and draft, each charge occurs once per possible
    # pairing of the two other components. Count these independently.
    total = count = 0
    for metres, sale, style, finish in data["orders"]:
        treatments = [setup + metres * rate for code, setup, rate, _ in data["finishes"]
                      if code == finish]
        for pattern, warp, density, width in data["drafts"]:
            if style != pattern:
                continue
            materials = [fixed + metres * rate for _, code, rate, fixed in data["yarns"]
                         if warp == code]
            picks = density * (100 * metres)
            weaving = [fixed + (picks // 100) * rate for _, reed, fixed, rate in data["looms"]
                       if reed - width >= 1]
            a, b, c = len(materials), len(treatments), len(weaving)
            count += a * b * c
            total += metres * sale * a * b * c
            total -= sum(materials) * b * c
            total -= sum(treatments) * a * c
            total -= sum(weaving) * a * b
    return total, count


def hand_check():
    data = {
        "orders": ((2, 500, 9, 5),),
        "drafts": ((9, 3, 25, 150),),
        "yarns": ((8, 3, 90, 40),),
        "finishes": ((5, 50, 10, 11),),
        "looms": ((1, 150, 40, 7),),
    }
    assert direct(data) == 0 and invoices(data) == (0, 0)
    data["looms"] += ((2, 151, 100, 4),)
    assert direct(data) == 410 and invoices(data) == (410, 1)
    data["looms"] += ((3, 152, 1000, 4),)
    assert direct(data) == -80 and invoices(data) == (-80, 2)


def main():
    syntax()
    hand_check()
    rng = Random(713927)
    for seed in (0, 1, 2, -11, 173, 2**45):
        for n in (1, 2, 3, 4, 5, 7, 9, 12, 16):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            expected, count = invoices(data)
            actual = direct(data)
            assert type(actual) is int and actual == expected and count > 0
            shuffled = {}
            for key, rows in data.items():
                reordered = list(rows)
                rng.shuffle(reordered)
                shuffled[key] = tuple(reordered)
            assert direct(shuffled) == expected
    schema(generate(43, 8192), 8192)


if __name__ == "__main__":
    main()
