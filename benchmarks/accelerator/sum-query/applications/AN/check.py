"""Check the query syntax and reconstruct small moving totals independently."""

import ast
import builtins
from collections import Counter
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = {"manifest", "models", "linings", "legs"}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, names, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Subscript):
        names.add(field(node))
        return 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    ln, lt = arithmetic(node.left, names, depth + 1)
    rn, rt = arithmetic(node.right, names, depth + 1)
    return ln + rn + 1, lt * rt if isinstance(node.op, ast.Mult) else lt + rt


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf8"))
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr) and isinstance(fn.body[-1], ast.Return)
    call = statement.value
    assert ast.dump(call) == ast.dump(fn.body[-1].value)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4

    previous = set()
    tables = set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not iskeyword(name) and name not in vars(builtins)
        assert len(clause.ifs) == int(bool(previous))
        for condition in clause.ifs:
            assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
            assert isinstance(condition.ops[0], ast.Eq)
            left, right = field(condition.left), field(condition.comparators[0])
            assert (left == row and right in previous) or (right == row and left in previous)
        previous.add(row)
        tables.add(table)
    assert tables == TABLES and len(previous | tables) == 8
    names = set()
    nodes, terms = arithmetic(gen.elt, names)
    assert names == previous and nodes <= 64 and terms == 8


def schema(data, n):
    assert type(data) is dict and set(data) == TABLES
    assert len(data["manifest"]) == n
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and 1 <= len(table) <= n
        rows = table if n < 8192 else table[:1] + table[-1:]
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def independent(data):
    sizes = {code: (x, y, z) for code, x, y, z in data["models"]}
    pads = {code: (x, y, z) for code, x, y, z in data["linings"]}
    assert len(sizes) == len(data["models"]) and len(pads) == len(data["linings"])
    capacity = Counter()
    for move, model, count, lining in data["manifest"]:
        length, width, height = sizes[model]
        end, side, horizontal = pads[lining]
        assert count > 0 and length > 2 * end and width > 2 * side and height > 2 * horizontal
        # Remove three pairs of disjoint slabs from the unlined volume.
        volume = length * width * height
        volume -= 2 * end * width * height
        length -= 2 * end
        volume -= length * 2 * side * height
        width -= 2 * side
        volume -= length * width * 2 * horizontal
        capacity[move] += count * volume

    kilometres = Counter()
    last_stop = {}
    for start, end, move, distance in data["legs"]:
        assert distance > 0 and start != end
        if move in last_stop:
            assert start == last_stop[move]
        last_stop[move] = end
        kilometres[move] += distance
    assert capacity.keys() == kilometres.keys()
    return sum(volume * kilometres[move] for move, volume in capacity.items())


def main():
    syntax()
    for seed in (-17, 0, 1, 2, 71, 1009):
        for n in (1, 2, 3, 5, 8, 13, 16, 19, 24, 31):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            if n >= 16:
                lots = Counter(row[0] for row in data["manifest"])
                segments = Counter(row[2] for row in data["legs"])
                assert any(lots[k] > 1 and segments[k] > 1 for k in lots)
            result = direct(data)
            assert type(result) is int and result == independent(data) > 0, (seed, n)

    # Two lots share both legs. Their three lined crates each hold 8 x 6 x 4 cm.
    example = {
        "manifest": ((7, 31, 1, 12), (7, 31, 2, 12)),
        "models": ((31, 10, 10, 10),),
        "linings": ((12, 1, 2, 3),),
        "legs": ((1, 2, 7, 4), (2, 3, 7, 6)),
    }
    assert direct(example) == independent(example) == 5760
    schema(generate(27, 8192), 8192)
    print("Query syntax, 60 seeded totals, one hand calculation and maximum generation passed.")


if __name__ == "__main__":
    main()
