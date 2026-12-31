"""Inspect the two fixed syntax trees as data and price the corrections by hand."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def operation(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Mult: "*"}[type(node.op)]
        return (op, operation(node.left), operation(node.right))
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
    rhs = test.comparators[0]
    assert isinstance(rhs, ast.Constant) and type(rhs.value) is int and rhs.value == 0
    comparison = {ast.LtE: "<=", ast.Gt: ">"}[type(test.ops[0])]
    return ("if", comparison, operation(test.left), operation(node.body), operation(node.orelse))


def inspect(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and len(params) <= 64
    for name in params:
        assert type(name) is str and re.fullmatch("[a-z][a-z0-9_]*", name)
        assert not keyword.iskeyword(name) and name != "x" and name not in vars(builtins)

    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and operation(call.func) == "sum"
    assert len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 1
    loop = gen.generators[0]
    assert operation(loop.target) == "x" and not loop.ifs and not loop.is_async
    assert isinstance(loop.iter, ast.Call) and operation(loop.iter.func) == "range"
    assert len(loop.iter.args) == 1 and not loop.iter.keywords
    stop = operation(loop.iter.args[0])
    issues = []
    if stop != "n":
        assert stop == ("*", "n", "units")
        issues.append("wrong stop")

    expr = operation(gen.elt)
    if expr[0] == "+":
        kind = "orders"
        a, b, c = "qa", "qb", "qc"
        condition = expr[1][2]
        assert expr == ("+", ("*", "units", condition), "fee")
        assert condition == ("if", "<=", condition[2], "sale", "regular")
    else:
        kind = "packs"
        condition = expr[2]
        assert expr == ("*", "packs", condition)
        assert condition == ("if", ">", condition[2], ("+", "base", ("*", "step", "x")), "flat")
        a, b, c = "sa", "sb", condition[2][2]
        assert c in ("sc", "sb")
    assert condition[2] == ("+", ("+", ("*", ("*", a, "x"), "x"), ("*", b, "x")), c)
    coefficients = {a, b, c}
    if len(coefficients) != 3:
        issues.append("reused coefficient")
    assert params[a] != 0

    used = {v.id for v in ast.walk(call) if isinstance(v, ast.Name)} - {"sum", "x", "range"}
    issues.extend("missing " + k for k in used - params.keys())
    issues.extend("extra " + k for k in params.keys() - used)
    for name, value in params.items():
        assert type(value) in (int, bool)
        if type(value) is not int:
            issues.append("type " + name)
        elif name == "n":
            if not 0 <= value <= 10**15:
                issues.append("count bound")
        elif abs(value) > (10**30 if name in coefficients else 1000000):
            issues.append("magnitude " + name)
    return kind, issues


def check():
    expected = {
        "overcount": "count bound",
        "missingrate": "missing sale",
        "sparequantity": "extra quantity",
        "doublestop": "wrong stop",
        "flagpacks": "type packs",
        "manypacks": "magnitude packs",
        "widecoef": "magnitude sa",
        "sharedname": "reused coefficient",
    }
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8 and bad == cases()
    assert type(good) is tuple and len(good) == 2 and good == positive()
    seen = set()
    for records, width in ((bad, 3), (good, 4)):
        for record in records:
            assert type(record) is tuple and len(record) == width
            name, source, params = record[:3]
            assert type(name) is str and re.fullmatch("[a-z]+", name) and name not in seen
            seen.add(name)
            kind, errors = inspect(source, params)
            if width == 3:
                assert errors == [expected[name]], (name, errors)
            else:
                assert not errors and kind == name
                assert type(record[3]) is int and params["n"] <= 100
    assert seen == set(expected) | {"orders", "packs"}

    for name, _, p, total in good:
        if name == "orders":
            assert (p["qa"], p["qb"], p["qc"]) == (1, -6, 8)
            cost = 0
            for i in range(p["n"]):
                price = p["sale"] if 2 <= i <= 4 else p["regular"]
                cost += p["units"] * price + p["fee"]
            assert total == cost == 3 * 14 + 4 * 29
        else:
            assert (p["sa"], p["sb"], p["sc"]) == (1, -5, 4)
            cost = 0
            for i in range(p["n"]):
                price = p["flat"] if 1 <= i <= 4 else p["base"] + p["step"] * i
                cost += price * p["packs"]
            assert total == cost == 4 * (5 + 4 * 12 + 15 + 17 + 19)


if __name__ == "__main__":
    check()
