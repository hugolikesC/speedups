"""Inspect fixed syntax trees as data and check two small totals by hand."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def _shape(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value
    if isinstance(node, ast.UnaryOp):
        return type(node.op).__name__, _shape(node.operand)
    assert isinstance(node, ast.BinOp)
    return type(node.op).__name__, _shape(node.left), _shape(node.right)


def _schema(label, source, params):
    assert type(label) is str and label.isascii() and label.isidentifier() and label.islower()
    assert type(source) is str and source.isascii() and source.splitlines() == [source]
    assert 0 < len(source) <= 1024 and type(params) is dict
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and _shape(call.func) == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert not loop.is_async and not loop.ifs and _shape(loop.target) == "x"
    assert isinstance(loop.iter, ast.Call) and _shape(loop.iter.func) == "range"
    assert not loop.iter.keywords and list(map(_shape, loop.iter.args)) == ["n"]
    expr = gen.elt
    assert isinstance(expr, ast.IfExp) and isinstance(expr.test, ast.Compare)
    comparison, = expr.test.ops
    target, = expr.test.comparators
    assert _shape(target) == 0
    assert _shape(expr.test.left) == (
        "Add", ("Add", ("Mult", ("Mult", "curve", "x"), "x"), ("Mult", "tilt", "x")), "gap")
    names = {item.id for item in ast.walk(expr) if isinstance(item, ast.Name)}
    assert set(params) == (names - {"x"}) | {"n"}

    if label in {"exponent", "sequence", "penalty"}:
        assert isinstance(comparison, ast.NotEq)
        shift = ("Sub", "x", 2)
        yes = ("Pow", shift, 2) if label == "exponent" else ("Mult", shift, shift)
        no = "bonus"
    else:
        assert isinstance(comparison, ast.LtE)
        factor = "FloorDiv" if label == "division" else "Mult"
        yes = ("Add", (factor, "x", 2), "fee")
        no = {"remainder": ("Mod", "flat", 2), "negation": ("USub", "flat")}.get(label, "flat")
    assert (_shape(expr.body), _shape(expr.orelse)) == (yes, no)

    bad = {"flag": ("n", bool), "decimal": ("tilt", float),
           "text": ("fee", str), "sequence": ("bonus", list)}
    wrong = [(key, type(v)) for key, v in params.items() if type(v) is not int]
    assert wrong == ([bad[label]] if label in bad else [])
    for key, v in params.items():
        if type(v) is int:
            if key == "n":
                assert 0 <= v <= 100
            elif key in {"curve", "tilt", "gap"}:
                assert abs(v) <= 10**30
            else:
                assert abs(v) <= 1_000_000
    assert params["curve"] != 0
    if label == "sequence":
        assert params["n"] == 1 and params["gap"] != 0


def main():
    rejected, accepted = cases(), positive()
    assert type(rejected) is tuple and len(rejected) == 8
    assert type(accepted) is tuple and len(accepted) == 2
    assert all(type(t) is tuple and len(t) == 3 for t in rejected)
    assert all(type(t) is tuple and len(t) == 4 for t in accepted)
    assert {row[0] for row in rejected} == {
        "division", "exponent", "remainder", "negation", "flag", "decimal", "text", "sequence"}
    assert tuple(row[0] for row in accepted) == ("tariff", "penalty")
    for record in rejected + accepted:
        _schema(*record[:3])

    # An operator error keeps all parameter values. A type error keeps
    # the original expression, even when a shorter schedule hides the bonus.
    for label, source, params in rejected:
        control = accepted[1 if label in {"exponent", "sequence"} else 0]
        if label in {"division", "exponent", "remainder", "negation"}:
            assert params == control[2] and source != control[1]
        else:
            assert source == control[1]

    for label, _, p, expected in accepted:
        assert type(expected) is int and p["n"] == 8
        total = 0
        for i in range(p["n"]):
            test = p["curve"] * i * i + p["tilt"] * i + p["gap"]
            if label == "tariff":
                assert test == (i - 2) * (i - 5)
                total += i * 2 + p["fee"] if test <= 0 else p["flat"]
            else:
                assert test == (i - 1) * (i - 6)
                total += (i - 2) * (i - 2) if test != 0 else p["bonus"]
        if label == "tariff":
            assert total == expected == 4 * 6 + 7 + 9 + 11 + 13
        else:
            assert total == expected == 60 - 1 - 16 + 2 * 3
    print("OK")


if __name__ == "__main__":
    main()
