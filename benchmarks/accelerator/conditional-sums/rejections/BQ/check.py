"""Inspect the fixed comprehension shapes and check the two prices by hand."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


FAULTS = {
    "extra": ("unused", "basefee"),
    "prefix": ("unused", "band_"),
    "leading": ("name", "_base_fee"),
    "absent": ("missing", "after_5"),
    "shared": ("coefficient", "plot__a"),
    "stopuse": ("stop in body", "n"),
    "flag": ("stop type", "n"),
    "limit": ("price", "slot_fee_"),
}


def variable(node):
    assert isinstance(node, ast.Name)
    return node.id


def argument(node, function):
    assert isinstance(node, ast.Call) and variable(node.func) == function
    assert len(node.args) == 1 and not node.keywords
    return node.args[0]


def split(node, op):
    assert isinstance(node, ast.BinOp) and isinstance(node.op, op)
    return node.left, node.right


def coefficients(test):
    assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
    assert isinstance(test.ops[0], (ast.Lt, ast.LtE, ast.Eq))
    zero = test.comparators[0]
    assert isinstance(zero, ast.Constant) and type(zero.value) is int and zero.value == 0
    leading, c = split(test.left, ast.Add)
    square, linear = split(leading, ast.Add)
    product, x1 = split(square, ast.Mult)
    a, x2 = split(product, ast.Mult)
    b, x3 = split(linear, ast.Mult)
    assert variable(x1) == variable(x2) == variable(x3) == "x"
    return variable(a), variable(b), variable(c)


def shape(node):
    # Count nodes, depth and polynomial degree without computing a value.
    if isinstance(node, ast.Name):
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 0
    left, right = split(node, (ast.Add, ast.Mult))
    a, b, c = shape(left)
    d, e, f = shape(right)
    degree = c + f if isinstance(node.op, ast.Mult) else max(c, f)
    return 1 + a + d, 1 + max(b, e), degree


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and 1 <= len(params) <= 64
    tree = ast.parse(source, mode="eval")
    gen = argument(tree.body, "sum")
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 1
    loop = gen.generators[0]
    assert variable(loop.target) == "x" and not loop.ifs and not loop.is_async
    assert variable(argument(loop.iter, "range")) == "n"
    choice = gen.elt
    assert isinstance(choice, ast.IfExp)
    a, b, c = coefficients(choice.test)
    assert params[a] != 0
    yes, no = shape(choice.body), shape(choice.orelse)
    assert 1 + yes[0] + no[0] <= 95 and max(yes[1], no[1]) < 24
    assert max(yes[2], no[2]) <= 8

    errors = set()
    names = {node.id for node in ast.walk(choice) if isinstance(node, ast.Name)} - {"x"}
    if "n" in names:
        errors.add(("stop in body", "n"))
    names.add("n")
    for name in names - params.keys():
        errors.add(("missing", name))
    for name in params.keys() - names:
        errors.add(("unused", name))
    for name in names | params.keys():
        assert type(name) is str
        if (not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name) or keyword.iskeyword(name)
                or name in vars(builtins) or name == "x"):
            errors.add(("name", name))
    for name in (a, b, c):
        if (a, b, c).count(name) > 1:
            errors.add(("coefficient", name))
    for name, value in params.items():
        if name == "n":
            if type(value) is not int:
                assert type(value) is bool
                errors.add(("stop type", name))
            else:
                assert 0 <= value <= 100
        else:
            assert type(value) is int
            if name in (a, b, c):
                assert abs(value) <= 10**30
            elif abs(value) > 1000000:
                errors.add(("price", name))
    return errors


def verify_prices(good):
    fees, slots = good
    assert fees[0] == "fees" and slots[0] == "slots"
    p = fees[2]
    total = 0
    for i in range(p["n"]):
        in_band = p["band_a"] * i * i + p["band_b"] * i + p["band_c"] <= 0
        assert in_band == (2 <= i <= 4)
        total += p["base_fee"] + p["step_2"] * i if in_band else p["flat__fee"]
    assert fees[3] == total == 18 + 21 + 24 + 4 * 5
    p = slots[2]
    total = 0
    for i in range(p["n"]):
        special = p["plot__a"] * i * i + p["plot_b"] * i + p["plot_3"] == 0
        assert special == (i == 1)
        total += p["slot_fee_"] if special else 2 * i + p["base_0"]
    assert slots[3] == total == 1000000 + 3 + 7 + 9 + 11


def verify_corrections(bad, good):
    fees, slots = good
    for label, source, params in bad:
        fixed = params.copy()
        if label in ("extra", "prefix"):
            del fixed[FAULTS[label][1]]
            assert (source, fixed) == fees[1:3]
        elif label == "flag":
            fixed["n"] = 7
            assert (source, fixed) == fees[1:3]
        elif label == "limit":
            fixed["slot_fee_"] -= 1
            assert (source, fixed) == slots[1:3]


def main():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8 and cases() == bad
    assert type(good) is tuple and len(good) == 2 and positive() == good
    assert all(type(case) is tuple and len(case) == 3 for case in bad)
    assert all(type(case) is tuple and len(case) == 4 and type(case[3]) is int for case in good)
    labels = [case[0] for case in bad + good]
    assert len(set(labels)) == 10 and set(labels[:8]) == FAULTS.keys()
    assert all(type(s) is str and re.fullmatch("[a-z]+", s) for s in labels)
    for label, source, params in bad:
        assert inspect_case(source, params) == {FAULTS[label]}
    for _, source, params, _ in good:
        assert not inspect_case(source, params)
    verify_corrections(bad, good)
    verify_prices(good)


if __name__ == "__main__":
    main()
