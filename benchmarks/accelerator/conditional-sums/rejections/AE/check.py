"""Validate the fixed syntax as data and count the numeric violations."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and 1 <= len(params) <= 64
    assert all(type(v) is int for v in params.values())
    for name in params:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and name not in vars(builtins) and name != "x"

    module = ast.parse(source)
    statement, = module.body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    clause, = gen.generators
    assert clause.target.id == "x" and not clause.ifs and not clause.is_async
    assert ast.dump(clause.iter) == ast.dump(ast.parse("range(n)").body[0].value)
    names = {node.id for node in ast.walk(gen.elt) if isinstance(node, ast.Name)}
    assert "n" not in names and params.keys() == (names - {"x"}) | {"n"}

    problems = []
    if not 0 <= params["n"] <= 10**15:
        problems.append(("n", params["n"]))
    for key, value in params.items():
        if key == "n":
            continue
        limit = 10**30 if key in ("a", "b", "c") else 1000000
        if not -limit <= value <= limit:
            problems.append((key, value))

    shape = ast.dump(ast.parse("a*x*x + b*x + c").body[0].value)

    def stats(node):
        if isinstance(node, ast.IfExp):
            test = node.test
            assert isinstance(test, ast.Compare) and ast.dump(test.left) == shape
            op, = test.ops
            assert isinstance(op, (ast.Lt, ast.LtE, ast.Eq, ast.NotEq, ast.GtE, ast.Gt))
            zero, = test.comparators
            assert ast.get_source_segment(source, zero) == "0"
            first, second, multiply = node.body, node.orelse, False
        elif isinstance(node, ast.BinOp):
            assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
            first, second = node.left, node.right
            multiply = isinstance(node.op, ast.Mult)
        elif isinstance(node, ast.Name):
            assert node.id not in ("n", "a", "b", "c")
            return 1, 1, int(node.id == "x")
        else:
            negative = isinstance(node, ast.UnaryOp)
            if negative:
                assert isinstance(node.op, ast.USub)
                node = node.operand
            assert isinstance(node, ast.Constant) and type(node.value) is int
            assert ast.get_source_segment(source, node) == str(node.value)
            value = -node.value if negative else node.value
            if abs(value) > 1000000:
                problems.append(("literal", value))
            return 1, 1, 0
        n1, d1, p1 = stats(first)
        n2, d2, p2 = stats(second)
        return 1 + n1 + n2, 1 + max(d1, d2), p1 + p2 if multiply else max(p1, p2)

    assert any(isinstance(node, ast.IfExp) for node in ast.walk(gen.elt))
    assert params["a"] != 0
    nodes, depth, degree = stats(gen.elt)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    return problems


def check():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    assert all(type(row) is tuple and len(row) == 3 for row in bad)
    assert all(type(row) is tuple and len(row) == 4 for row in good)
    labels = {row[0] for row in bad + good}
    assert len(labels) == 10 and all(s.isascii() and s.isalpha() and s.islower() for s in labels)
    errors = {
        "lowleaf": ("literal", -1000001), "highleaf": ("literal", 1000001),
        "lowrate": ("rate", -1000001), "highrate": ("rate", 1000001),
        "lowoffset": ("c", -10**30 - 1), "highcurve": ("a", 10**30 + 1),
        "lowstop": ("n", -1), "highstop": ("n", 10**15 + 1),
    }
    for label, source, params in bad:
        assert inspect_case(source, params) == [errors[label]]

    originals = {name: (source, p) for name, source, p in bad}
    for label, source, p, expected in good:
        assert inspect_case(source, p) == []
        assert type(expected) is int and p["n"] <= 100
        values = [(p["a"] * x + p["b"]) * x + p["c"] for x in range(p["n"])]
        if label == "leaffloor":
            original, params = originals["lowleaf"]
            assert p == params and original.split("-1000001") == source.split("-1000000")
            # Only positions strictly between 1 and 5 receive a debit.
            assert [i for i, v in enumerate(values) if v < 0] == [2, 3, 4]
            total = sum(-1000000 if v < 0 else 1000000 for v in values)
            assert expected == total == (4 - 3) * 1000000
        else:
            assert label == "offsetfloor"
            original, params = originals["lowoffset"]
            assert source == original and p == (params | {"c": -10**30})
            # On nonnegative positions, x squared is one exactly at x = 1.
            assert [i for i, v in enumerate(values) if v == 0] == [1]
            total = sum(p["rate"] * (x + 1) if v == 0 else -4 for x, v in enumerate(values))
            assert expected == total == 2 * 1000000 - 5 * 4


if __name__ == "__main__":
    check()
