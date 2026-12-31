"""Validate the one-line query and separately tally crew time by person."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    query, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    func, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (node for node in func.body if isinstance(node, ast.Return))
    assert ast.dump(query.value) == ast.dump(returned.value)
    call = query.value
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    first, second = gen.generators
    names = (first.target.id, first.iter.id, second.target.id, second.iter.id)
    assert len(set(names)) == 4
    assert all(x[0].isalpha() and x not in vars(builtins) and not keyword.iskeyword(x)
               for x in names)
    assert not first.ifs and len(second.ifs) == 1
    assert type(second.ifs[0].ops[0]) is ast.Lt

    def shape(expr):
        if isinstance(expr, ast.Subscript):
            assert expr.value.id in ("packet", "shift")
            assert type(expr.slice.value) is int and 0 <= expr.slice.value <= 3
            return 1, 1, 1
        assert type(expr) is ast.BinOp and type(expr.op) in (ast.Add, ast.Sub, ast.Mult)
        a, b, c = shape(expr.left)
        d, e, f = shape(expr.right)
        return a+d+1, 1+max(b, e), c*f if type(expr.op) is ast.Mult else c+f

    nodes, depth, terms = shape(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms == 8


def schema(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"packets", "shifts"}
    assert data == generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i, row in enumerate(table, 1):
            assert type(row) is tuple and len(row) == 4 and row[0] == i
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
            assert row[2] > 0 and row[3] > 0
    return data


def tally(data):
    assert max(map(len, data.values())) <= 24
    worker_minutes = 0
    counts = []
    options = [0] * len(data["packets"])
    ties = 0
    for _, arrival, workers, leads in data["shifts"]:
        available = 0
        for j, (_, release, assembly, handover) in enumerate(data["packets"]):
            if release == arrival:
                ties += 1
            if release <= arrival:
                continue
            available += 1
            options[j] += 1
            finish = release + assembly + handover
            for _ in range(workers):
                worker_minutes += finish - arrival
            for _ in range(leads):
                worker_minutes += finish - arrival
        counts.append(available)
    result = direct(data)
    assert type(result) is int and result == worker_minutes
    if len(counts) >= 16:
        assert ties and min(counts) < max(counts) and max(counts) >= 2
        assert min(options) < max(options) and max(options) >= 2
    return result


def main():
    check_source()
    hand = {"shifts": ((1, -10, 2, 1), (2, 0, 4, 1)),
            "packets": ((1, 0, 15, 5), (2, 10, 20, 5))}
    assert tally(hand) == 90 + 135 + 175
    for seed in range(16):
        for n in (1, 2, 3, 4, 7, 8, 13, 16, 19, 24):
            assert tally(schema(seed, n)) > 0
    assert generate(1, 9) != generate(2, 9)
    for n in (127, 513, 8192):
        schema(17, n)


if __name__ == "__main__":
    main()
