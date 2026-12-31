"""Check source identity, compatibility and deposit exposure."""

import ast
import builtins
from itertools import product
import keyword
from math import prod
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from workload import SOURCE, direct, generate


TABLES = ("lenses", "rentals", "packs", "policies")
ROWS = ("lens", "hire", "pack", "rule")


def column(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in ROWS and isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id, node.slice.value


def formula(node, fields):
    if isinstance(node, ast.Subscript):
        fields.add(column(node))
        return 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Add))
    x, h = formula(node.left, fields)
    y, k = formula(node.right, fields)
    return (x * y if isinstance(node.op, ast.Mult) else x + y), 1 + max(h, k)


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    tree = ast.parse((ROOT / "workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in tree.body if isinstance(s, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in s.targets))
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = (s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    returned, = (s.value for s in function.body if isinstance(s, ast.Return))
    text, = ast.parse(SOURCE).body
    assert isinstance(text, ast.Expr) and ast.dump(text.value) == ast.dump(returned)
    assert isinstance(returned, ast.Call) and not returned.keywords
    assert isinstance(returned.func, ast.Name) and returned.func.id == "sum"
    query, = returned.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4

    identifiers = ROWS + TABLES
    assert len(set(identifiers)) == len(identifiers)
    for key in identifiers:
        assert key.isascii() and key.isidentifier() and not key.startswith("_")
        assert not keyword.iskeyword(key) and not hasattr(builtins, key)
    links = []
    for index, clause in enumerate(query.generators):
        assert isinstance(clause.target, ast.Name) and clause.target.id == ROWS[index]
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == TABLES[index]
        assert not clause.is_async and len(clause.ifs) == int(index > 0)
        for condition in clause.ifs:
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            right, = condition.comparators
            assert isinstance(op, ast.Eq)
            links.append((column(condition.left), column(right)))
    assert links == [(("hire", 0), ("lens", 2)), (("lens", 3), ("pack", 1)),
                     (("rule", 0), ("lens", 0))]
    fields = set()
    terms, depth = formula(query.elt, fields)
    assert terms == 12 and depth <= 16 and len(list(ast.walk(query.elt))) <= 64
    assert {name for name, _ in fields} == set(ROWS)


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    assert all(type(k) is str for k in data)
    for key, stride in zip(TABLES, (2, 1, 3, 4)):
        records = data[key]
        assert type(records) is tuple and len(records) == (n + stride - 1) // stride
        for record in records:
            assert type(record) is tuple and len(record) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in record)
    assert all(days > 0 and min(outbound, back) >= 0
               for _, days, outbound, back in data["rentals"])
    assert all(0 < a <= 100 and 0 < b <= 100 and lag >= 0
               for _, a, b, lag in data["policies"])
    assert len({p[0] for p in data["packs"]}) == len(data["packs"])


def ledger(data, known=None):
    """Accrue separate item deposits over the four stages of each hire."""
    assert prod(map(len, data.values())) <= 4096
    packages = exposure = 0
    for hire, rule, pack, lens in product(data["rentals"], data["policies"],
                                          data["packs"], data["lenses"]):
        if (hire[0], rule[0], pack[1]) != (lens[2], lens[0], lens[3]):
            continue
        packages += 1
        for dollars, percent in ((pack[2], rule[1]), (pack[3], rule[1]), (lens[1], rule[2])):
            cents = dollars * 100
            held = cents * percent // 100
            for days in (hire[2], hire[1], hire[3], rule[3]):
                exposure += held * days
    actual = direct(data)
    assert type(actual) is int and actual == exposure
    if known is not None:
        assert (packages, exposure) == known
    return packages


def examples():
    # A 50 dollar lens deposit and two filter deposits of 10 and 15
    # dollars each stay outstanding for seven days.
    data = {
        "lenses": ((2, 500, 9, 67),),
        "rentals": ((9, 3, 1, 2), (8, 3, 1, 2)),
        "packs": ((21, 67, 40, 60), (22, 77, 40, 60)),
        "policies": ((2, 25, 10, 1), (1, 25, 10, 1)),
    }
    ledger(data, (1, 52_500))
    data["packs"] += ((23, 67, 40, 60),)
    ledger(data, (2, 105_000))
    data["rentals"] = data["rentals"][1:]
    ledger(data, (0, 0))


def main():
    syntax()
    examples()
    for n in (True, 0, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError(n)
    assert generate(8, 2) == {
        "lenses": ((1, 420, 0, 58),),
        "rentals": ((0, 2, 1, 1), (1, 2, 1, 1)),
        "packs": ((10000, 58, 37, 91),),
        "policies": ((1, 30, 14, 1),),
    }
    for seed in (2, 8, 17, 39, 401, 902):
        for n in (1, 2, 4, 6, 8, 11, 13, 16):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            count = ledger(data)
            assert count > 0
            if n == 16:
                band, _, mount, thread = data["lenses"][0]
                assert sum((x[0], x[2], x[3]) == (band, mount, thread)
                           for x in data["lenses"]) >= 2
                assert sum(x[0] == mount for x in data["rentals"]) >= 2
                assert sum(x[1] == thread for x in data["packs"]) >= 2
                assert sum(x[0] == band for x in data["policies"]) >= 2
    large = generate(589, 8192)
    schema(large, 8192)
    assert large == generate(589, 8192)
    print("Checks passed.")


if __name__ == "__main__":
    main()
