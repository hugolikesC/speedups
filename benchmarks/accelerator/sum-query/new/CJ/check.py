"""Check the syntax and count physical seat markings on small plans."""

import ast
import builtins
from collections import Counter, defaultdict
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


NAMES = {"plots", "bands", "spans", "benches"}


def check_formula():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.splitlines(keepends=True) == [SOURCE] and SOURCE == SOURCE.strip()
    query = ast.parse(SOURCE, mode="eval").body
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    assert len(fn.body) == 5 and isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(query)
    bindings = set()
    for statement in fn.body[:-1]:
        name = statement.targets[0].id
        assert statement.value.value.id == "data" and statement.value.slice.value == name
        bindings.add(name)
    assert bindings == NAMES

    assert isinstance(query, ast.Call) and query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    variables = set()
    tables = set()
    for clause in gen.generators:
        var, table = clause.target.id, clause.iter.id
        for name in (var, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
        assert var not in variables and table not in tables and not clause.is_async
        if variables:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            a = test.left.value.id
            b = test.comparators[0].value.id
            assert var in (a, b) and (a in variables or b in variables)
        else:
            assert not clause.ifs
        variables.add(var)
        tables.add(table)
    assert tables == NAMES and variables.isdisjoint(tables)
    for field in ast.walk(gen):
        if isinstance(field, ast.Subscript):
            assert field.value.id in variables
            assert type(field.slice.value) is int and 0 <= field.slice.value < 4
    nodes, depth, terms = bounds(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def bounds(node):
    if isinstance(node, ast.Subscript):
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub))
    a, d, p = bounds(node.left)
    b, e, q = bounds(node.right)
    terms = p * q if isinstance(node.op, ast.Mult) else p + q
    return 1 + a + b, 1 + max(d, e), terms


def schema(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == NAMES
    assert data == generate(seed, n)
    assert len(data["plots"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)

    plots, bands = data["plots"], data["bands"]
    spans, benches = data["spans"], data["benches"]
    assert all(0 <= reserved < blocks for _, _, blocks, reserved in plots)
    assert all(repeats > 0 for _, _, repeats, _ in bands)
    assert all(0 <= gaps < bays for _, bays, _, gaps in spans)
    assert all(length == seats * pitch and seats > 0 and pitch > 0
               for _, length, seats, pitch in benches)
    assert len({b[0] for b in benches}) == len(benches)
    used = Counter(p[1] for p in plots)
    defined = Counter(b[0] for b in bands)
    assert used.keys() == defined.keys()
    assert {b[1] for b in bands} <= {s[0] for s in spans}
    assert {s[2] for s in spans} <= {b[0] for b in benches}
    if n >= 16:
        assert any(used[key] > 1 and defined[key] > 1 for key in used)
    return data


def count_markings(data):
    # Expand a row into actual benches, then a block into individual rows.
    markings = {ref: range(pitch, length + 1, pitch)
                for ref, length, _, pitch in data["benches"]}
    rows = defaultdict(list)
    for row, bays, model, gaps in data["spans"]:
        for _ in range(gaps, bays):
            rows[row].append(markings[model])
    layouts = defaultdict(list)
    for layout, row, repeats, _ in data["bands"]:
        for _ in range(repeats):
            layouts[layout].append(rows[row])

    count = 0
    for _, layout, blocks, reserved in data["plots"]:
        for _ in range(reserved, blocks):
            for row in layouts[layout]:
                for bench in row:
                    for _ in bench:
                        count += 1
    return count


def main():
    check_formula()
    hand = {
        "plots": ((0, 10, 3, 1), (1, 10, 1, 0), (2, 20, 1, 1)),
        "bands": ((10, 30, 2, 1), (10, 31, 1, 2), (20, 30, 3, 1)),
        "spans": ((30, 3, 7, 1), (30, 1, 8, 0), (31, 2, 8, 1)),
        "benches": ((7, 150, 3, 50), (8, 200, 4, 50)),
    }
    assert direct(hand) == count_markings(hand) == 72
    for seed in (-9, 0, 1, 2, 43, 99, 7893, 2**40):
        for n in (1, 2, 3, 5, 8, 12, 16, 21):
            data = schema(seed, n)
            actual = direct(data)
            assert type(actual) is int and actual == count_markings(data) > 0, (seed, n)
    assert generate(1, 16) != generate(2, 16)
    schema(97, 8192)
    print("Formula, hand calculation, 64 tiny queries and maximum generation passed")


if __name__ == "__main__":
    main()
