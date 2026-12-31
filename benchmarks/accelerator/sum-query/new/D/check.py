"""Check the source, the table schema and the mass calculation."""

import ast
import builtins
import keyword
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def dimensions(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant)
        field = node.slice.value
        assert type(field) is int and 0 <= field <= 3
        return 1, 1, 1, {node.value.id}
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, d, t, x = dimensions(node.left)
    b, e, u, y = dimensions(node.right)
    terms = t * u if isinstance(node.op, ast.Mult) else t + u
    return a + b + 1, max(d, e) + 1, terms, x | y


def check_source():
    assert type(SOURCE) is str and 1 <= len(SOURCE) <= 800
    assert "\r" not in SOURCE and "\n" not in SOURCE
    statements = ast.parse(SOURCE).body
    assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
    call = statements[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        for obj in (clause.target, clause.iter):
            assert isinstance(obj, ast.Name)
            name = obj.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins)
        rows.add(clause.target.id)
        tables.add(clause.iter.id)
    assert len(rows | tables) == 8
    nodes, depth, terms, variables = dimensions(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and variables == rows

    code = Path(__file__).with_name("workload.py").read_text(encoding="utf-8")
    module = ast.parse(code)
    source = next(x for x in module.body if isinstance(x, ast.Assign)
                  and isinstance(x.targets[0], ast.Name) and x.targets[0].id == "SOURCE")
    assert isinstance(source.value, ast.Constant) and source.value.value == SOURCE
    fn = next(x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(fn.body[-1].value)
    return tables


def independent(data):
    grams = Fraction()
    for job, system, cloth, finish in product(
        data["orders"], data["mechanisms"], data["fabrics"], data["coatings"]
    ):
        opening, drop, per_room, rooms = job
        clearance, circumference, turns, pocket = system
        width = opening - clearance
        panel = width * drop
        extra = width * pocket + turns * width * circumference
        # Convert square millimetres to counts of 100 square centimetre coupons.
        coupons = Fraction(panel + extra, 10_000)
        bare_grams = coupons * cloth[0] / 1000
        wet_grams = coupons * finish[0] / 100
        dry_grams = wet_grams * Fraction(finish[1], 1000) * finish[2]
        grams += rooms * per_room * (bare_grams + dry_grams)
    return grams * 10**9


def checked(data):
    actual = direct(data)
    assert type(actual) is int and actual == independent(data)
    return actual


def main():
    names = check_source()
    for n in (1, 3, 6, 9, 16, 8192):
        for seed in range(10 if n <= 9 else 1):
            data = generate(seed, n)
            assert type(data) is dict and set(data) == names
            assert max(map(len, data.values())) == n
            for table in data.values():
                assert type(table) is tuple and 1 <= len(table) <= n
                if n >= 16:
                    assert len(table) > 1
                for row in table:
                    assert type(row) is tuple and len(row) == 4
                    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            clearances = [row[0] for row in data["mechanisms"]]
            widths = [row[0] for row in data["orders"]]
            assert min(widths) > max(clearances)
            assert max(widths) - min(clearances) <= min(row[1] for row in data["fabrics"])
            if n <= 16:
                assert data == generate(seed, n)
                checked(data)

    # Six panels of two square metres, each at 230 grams per square metre.
    job = {"orders": ((1040, 1750, 2, 3),), "mechanisms": ((40, 100, 2, 50),),
           "fabrics": ((2000, 2000, 4, 0),), "coatings": ((30, 500, 2, 0),)}
    assert checked(job) == 2_760_000_000_000
    print("OK")


if __name__ == "__main__":
    main()
