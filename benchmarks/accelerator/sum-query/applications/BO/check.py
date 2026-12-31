"""Audit the literal query and compare small batches with itemized invoices."""

import ast
import builtins
import keyword
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


NAMES = ("orders", "slides", "drawers", "fitters")


def name(node):
    assert isinstance(node, ast.Name)
    text = node.id
    assert text.isascii() and text.isidentifier() and not text.startswith("_")
    assert not keyword.iskeyword(text) and not hasattr(builtins, text)
    return text


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index < 4
    return name(node.value), index


def arithmetic(node, used):
    if isinstance(node, ast.Subscript):
        used.add(field(node)[0])
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, h, m = arithmetic(node.left, used)
        right, k, n = arithmetic(node.right, used)
        terms = m * n if isinstance(node.op, ast.Mult) else m + n
        return 1 + left + right, 1 + max(h, k), terms
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        node = node.operand
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1_000_000
    return 1, 1, 1


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (n.value for n in module.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in n.targets))
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    func, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    statement, = (n for n in func.body if isinstance(n, ast.Return))
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    call = expression.value
    assert ast.dump(call) == ast.dump(statement.value)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4

    rows = []
    conditions = []
    for i, clause in enumerate(gen.generators):
        assert not clause.is_async and name(clause.iter) == NAMES[i]
        row = name(clause.target)
        assert row not in rows and row not in NAMES
        assert len(clause.ifs) == int(i > 0)
        if i:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            other, = test.comparators
            left, right = field(test.left), field(other)
            assert left[0] == row and right[0] in rows
            conditions.append((left, type(op), right))
        rows.append(row)
    assert conditions == [
        (("rail", 0), ast.Lt, ("job", 1)),
        (("box", 0), ast.Eq, ("rail", 1)),
        (("team", 0), ast.GtE, ("box", 3)),
    ]
    used = set()
    nodes, depth, terms = arithmetic(gen.elt, used)
    assert used == set(rows) and nodes <= 64 and depth <= 16 and terms <= 12


def schema(data, n):
    assert type(data) is dict and tuple(data) == NAMES
    for table, divisor in zip(data.values(), (1, 2, 3, 4)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    assert all(q > 0 and depth > 0 and levels > 0 and budget > 0
               for q, depth, levels, budget in data["orders"])
    assert all(code // 2 == length for length, code, _, _ in data["slides"])
    assert all(1 <= grade <= 3 for _, _, _, grade in data["drawers"])
    assert all(1 <= grade <= 3 for grade, _, _, _ in data["fitters"])


def invoices(data):
    """Price physical items by line, visiting candidate teams first."""
    assert prod(map(len, data.values())) <= 5000
    total = count = 0
    for skill, rate, adjustment, visit in data["fitters"]:
        for code, drawer_price, assembly, needed in data["drawers"]:
            if needed > skill:
                continue
            for length, mount, slide_price, fitting in data["slides"]:
                if (length, mount % 2) != divmod(code, 2):
                    continue
                for cabinets, space, levels, allowance in data["orders"]:
                    if space - length < 1:
                        continue
                    pieces = cabinets * levels
                    hardware = pieces * slide_price + pieces * drawer_price
                    labour = (pieces * assembly + pieces * fitting + cabinets * adjustment) * rate
                    total += cabinets * allowance - hardware - labour - visit
                    count += 1
    answer = direct(data)
    assert type(answer) is int and answer == total, (answer, total)
    return count, answer


def boundaries():
    data = {
        "orders": ((2, 450, 3, 20000),),
        "slides": ((449, 898, 1000, 4), (450, 900, 1000, 4), (451, 902, 1000, 4)),
        "drawers": ((898, 2000, 6, 2), (899, 2000, 6, 2),
                    (900, 2000, 6, 2), (902, 2000, 6, 2)),
        "fitters": ((2, 50, 5, 1700), (1, 50, 5, 1700)),
    }
    # Six sets of hardware, 70 minutes of labour and one trip cost 23200.
    assert invoices(data) == (1, 16800)
    data["slides"] *= 2
    assert invoices(data) == (2, 33600)
    data["orders"] += ((2, 450, 3, 3200),)
    assert invoices(data) == (4, 0)
    data["orders"] = ((2, 449, 3, 20000),)
    assert invoices(data) == (0, 0)


def main():
    syntax()
    boundaries()
    for invalid in (0, 8193, True):
        try:
            generate(11, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    assert generate(11, 3) == {
        "orders": ((4, 450, 3, 17900), (4, 400, 4, 20500), (2, 515, 3, 18680)),
        "slides": ((350, 700, 1200, 4), (350, 700, 994, 7)),
        "drawers": ((700, 1912, 9, 1),),
        "fitters": ((3, 100, 4, 4000),),
    }
    for seed in (0, 1, 3, 11, 87, 501):
        for n in (1, 2, 3, 4, 7, 9, 12, 16):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            count, _ = invoices(data)
            assert n == 1 or count > 0
            if n == 16:
                # The shortest system has multiple slides, boxes and qualified teams.
                assert sum(x[1] == 700 for x in data["slides"]) >= 2
                assert sum(x[0] == 700 for x in data["drawers"]) >= 2
                assert sum(x[0] >= 2 for x in data["fitters"]) >= 2
                assert count >= 8 * sum(x[1] > 350 for x in data["orders"])
    large = generate(912, 8192)
    schema(large, 8192)
    assert large == generate(912, 8192)
    print("Passed syntax checks, 48 tiny batches, boundary invoices and large generation.")


if __name__ == "__main__":
    main()
