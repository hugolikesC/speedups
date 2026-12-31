"""Check the static comprehension and reconcile tiny monthly invoices."""

import ast
import builtins
import keyword
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def arithmetic(node, variables):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, set()
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in variables
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1, {node.value.id}
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, t, a = arithmetic(node.left, variables)
    m, e, u, b = arithmetic(node.right, variables)
    terms = t * u if isinstance(node.op, ast.Mult) else t + u
    return n + m + 1, 1 + max(d, e), terms, a | b


def syntax():
    text = workload.SOURCE
    assert type(text) is str and len(text) <= 800 and text.splitlines() == [text]
    parsed = ast.parse(text)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    call = parsed.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    variables, tables = [], []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        variables.append(clause.target.id)
        tables.append(clause.iter.id)
    names = variables + tables
    assert len(set(names)) == 6 and tables == ["entrees", "sides", "drinks"]
    for name in names:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    count, depth, terms, used = arithmetic(gen.elt, variables)
    assert count <= 64 and depth <= 16 and terms == 10 and used == set(variables)

    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    assignment = next(node for node in module.body if isinstance(node, ast.Assign))
    assert assignment.targets[0].id == "SOURCE"
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == text
    fn = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(call)


def data_check(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is dict and workload.generate(seed, n) == data
    assert set(data) == {"entrees", "sides", "drinks"}
    assert len(data["entrees"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 < v <= 1_000_000 for v in row)
            assert row[2] % 40 == 0
    return data


def invoices(data):
    total = 0
    for bundle in product(data["entrees"], data["sides"], data["drinks"]):
        net, selections = -300, 1
        for price, groceries, kitchen, votes in bundle:
            net += 20 * price - groceries - kitchen
            selections *= votes
        total += net * selections
    return total


if __name__ == "__main__":
    syntax()
    for seed in (0, 1, 74, 193, 2735):
        for n in range(1, 11):
            sample = data_check(seed, n)
            assert workload.direct(sample) == invoices(sample)

    # Opposite 1,100-cent margins, each representing 30 vote combinations.
    positive = (400, 5000, 1600, 2)
    negative = (350, 6400, 1400, 2)
    sample = {"entrees": (positive,), "sides": ((100, 1500, 500, 3),),
              "drinks": ((50, 800, 200, 5),)}
    assert workload.direct(sample) == 33000
    sample["entrees"] = (positive, negative)
    assert workload.direct(sample) == 0
    data_check(37, 8192)
    print("Syntax, 50 invoice comparisons, signed checks and maximum generation passed.")
