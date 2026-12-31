"""Validate the expression and independently account for materials and time."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def shape(node):
    if isinstance(node, ast.Subscript):
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n1, d1, t1 = shape(node.left)
    n2, d2, t2 = shape(node.right)
    terms = t1 * t2 if isinstance(node.op, ast.Mult) else t1 + t2
    return 1 + n1 + n2, 1 + max(d1, d2), terms


def syntax():
    assert len(SOURCE) <= 800 and SOURCE.isascii() and SOURCE.splitlines() == [SOURCE]
    call = ast.parse(SOURCE, mode="eval").body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "direct")
    ret, = (node for node in ast.walk(function) if isinstance(node, ast.Return))
    assert ast.dump(call) == ast.dump(ret.value)
    assert call.func.id == "sum"
    gen, = call.args
    loops = gen.generators
    assert tuple(loop.iter.id for loop in loops) == ("batches", "coatings", "profiles", "tariffs")
    assert [len(loop.ifs) for loop in loops] == [0, 1, 0, 1]
    assert all(isinstance(loop.ifs[0].ops[0], ast.Eq) for loop in (loops[1], loops[3]))
    nodes, depth, terms = shape(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def validate(data, n):
    assert type(data) is dict and set(data) == {"batches", "coatings", "profiles", "tariffs"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 16 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and -1_000_000 <= field <= 1_000_000 for field in row)
    if n <= 16:
        for a, b in (("batches", "coatings"), ("profiles", "tariffs")):
            counts = Counter(row[0] for row in data[a])
            assert counts == Counter(row[0] for row in data[b])
            if n == 16:
                assert max(counts.values()) >= 2


def ledger(data):
    # Treat the two eligibility decisions independently. Price each matched
    # machine once per coated layer and once for its fixed setup charges.
    orders = material = passes = 0
    for finish, saleable, samples, layers in data["batches"]:
        for family, price, primer, mixing in data["coatings"]:
            if finish == family:
                orders += 1
                pieces = saleable + samples
                passes += pieces * layers
                material += mixing + primer * pieces + price * layers * pieces
    choices = running = fixed = 0
    for machine, duration, setup, cleanup in data["profiles"]:
        for equipment, cents, booking, rebate in data["tariffs"]:
            if machine == equipment:
                choices += 1
                running += cents * duration
                fixed += cents * setup + cents * cleanup + booking - rebate
    return material * choices + running * passes + fixed * orders


def check():
    syntax()
    example = {"batches": ((2, 10, 2, 3),), "coatings": ((2, 5, 4, 80),),
               "profiles": ((1, 2, 60, 18),), "tariffs": ((1, 2, 70, 15),)}
    assert direct(example) == ledger(example) == 308 + 355
    for seed in (-4294967359, -97, 0, 1, 12, 203, 5871, 91937):
        for n in range(1, 9):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == ledger(data)
        validate(generate(seed, 16), 16)
    validate(generate(981, 8192), 8192)


if __name__ == "__main__":
    check()
