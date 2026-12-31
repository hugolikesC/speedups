"""Check the comprehension without compiling or running its source string."""

import ast
import builtins
import inspect
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def field(node, names):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert node.value.id in names
    index = node.slice
    assert type(index) is ast.Constant and type(index.value) is int
    assert 0 <= index.value < 4
    return node.value.id


def arithmetic(node, names):
    if type(node) is ast.Subscript:
        return 1, 1, 1, {field(node, names)}
    if type(node) is ast.Constant:
        assert type(node.value) is int and -1000000 <= node.value <= 1000000
        return 1, 1, 1, set()
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, b, c, refs = arithmetic(node.left, names)
    d, e, f, more = arithmetic(node.right, names)
    return 1 + a + d, 1 + max(b, e), c * f if type(node.op) is ast.Mult else c + f, refs | more


def check_syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and type(parsed[0]) is ast.Expr
    call = parsed[0].value
    returned = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert type(returned) is ast.Return and ast.dump(returned.value) == ast.dump(call)
    assert type(call) is ast.Call and type(call.func) is ast.Name and call.func.id == "sum"
    assert not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 4
    names, sources, comparisons = set(), set(), []
    for i, clause in enumerate(gen.generators):
        assert not clause.is_async
        assert type(clause.iter) is ast.Name and type(clause.target) is ast.Name
        row, source = clause.target.id, clause.iter.id
        assert row != source
        for name in (row, source):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names and name not in sources
        assert len(clause.ifs) == int(i > 0)
        if clause.ifs:
            test = clause.ifs[0]
            assert type(test) is ast.Compare and len(test.ops) == len(test.comparators) == 1
            sides = {field(part, names | {row}) for part in (test.left, test.comparators[0])}
            assert row in sides and len(sides) == 2
            comparisons.append(type(test.ops[0]))
        names.add(row)
        sources.add(source)
    assert comparisons == [ast.Lt, ast.GtE, ast.Eq]
    nodes, depth, terms, used = arithmetic(gen.elt, names)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and used == names
    return sources


def checked(seed, n, names):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is dict and data.keys() == names and len(data["waves"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    return data


def invoice(data):
    # Calculate a charge schedule per shift before looking at any wave.
    crews = {}
    for shift, rate, scan, handle in data["pickers"]:
        size, seconds, lines, items = crews.get(shift, (0, 0, 0, 0))
        crews[shift] = (size + 1, seconds + rate, lines + scan * rate, items + handle * rate)

    totals = 0
    options = [0] * len(data["waves"])
    for capacity, speed, load, cents in data["carts"]:
        for cutoff, blocks, delay, shift in data["routes"]:
            people, per_second, per_line, per_item = crews.get(shift, (0, 0, 0, 0))
            fixed = people * cents * 10 + (delay + blocks * speed) * per_second
            for i, (ready, totes, lines, items) in enumerate(data["waves"]):
                if ready >= cutoff or totes > capacity:
                    continue
                options[i] += people
                totals += fixed + per_line * lines + per_item * items + totes * load * per_second
    return totals, options


def main():
    names = check_syntax()
    for seed in (0, 1, 2, 5, 27, 401, 987654):
        for n in (1, 2, 3, 4, 7, 9, 16, 20):
            data = checked(seed, n, names)
            total, options = invoice(data)
            result = direct(data)
            assert type(result) is int and result == total
            assert min(options) >= (2 if n >= 16 else 1)
    boundary = {
        "waves": ((15, 2, 3, 5),),
        "routes": ((15, 9, 0, 1), (30, 9, 10, 1)),
        "carts": ((1, 6, 4, 1), (2, 6, 4, 50)),
        "pickers": ((1, 9, 10, 2), (0, 7, 3, 2)),
    }
    assert invoice(boundary) == (1508, [1])
    assert direct(boundary) == 1508
    assert generate(1, 16) != generate(2, 16)
    checked(11, 8192, names)
    print("Syntax, 56 generated queries, eligibility boundaries and maximum size passed.")


if __name__ == "__main__":
    main()
