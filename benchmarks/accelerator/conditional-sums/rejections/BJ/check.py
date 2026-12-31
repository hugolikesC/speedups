"""Check syntax as data and count independent violations without running source."""

import ast
import builtins
import keyword
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases, positive


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source] and not source.endswith("\n")
    assert type(params) is dict and 1 <= len(params) <= 64
    for name, value in params.items():
        assert type(name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
        assert name != "x" and not keyword.iskeyword(name) and name not in vars(builtins)
        assert type(value) is int

    call = ast.parse(source, mode="eval").body
    assert type(call) is ast.Call and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert type(gen) is ast.GeneratorExp
    loop, = gen.generators
    assert not loop.ifs and not loop.is_async and loop.target.id == "x"
    assert type(loop.iter) is ast.Call and loop.iter.func.id == "range"
    assert not loop.iter.keywords and len(loop.iter.args) == 1 and loop.iter.args[0].id == "n"
    issues, coeffs, prices = [], set(), set()
    if not 0 <= params["n"] <= 10**15:
        issues.append(("stop", params["n"]))

    def stats(node):
        if type(node) is ast.Name:
            if node.id == "x":
                return 1, 1, 1
            assert node.id != "n"
            prices.add(node.id)
            return 0, 1, 1
        if type(node) in (ast.Constant, ast.UnaryOp):
            token = ast.get_source_segment(source, node)
            assert re.fullmatch(r"-?(0|[1-9][0-9]*)", token)
            if abs(int(token)) > 1000000:
                issues.append(("literal", int(token)))
            return 0, 1, 1
        if type(node) is ast.IfExp:
            test = ast.get_source_segment(source, node.test)
            match = re.fullmatch(
                r"(\w+)\*x\*x \+ (\w+)\*x \+ (\w+) (?:<=|>=|==|!=|<|>) 0", test
            )
            assert match and len(set(match.groups())) == 3
            assert params[match[1]] != 0
            coeffs.update(match.groups())
            left, right = node.body, node.orelse
            product = False
        else:
            assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
            left, right = node.left, node.right
            product = type(node.op) is ast.Mult
        ld, lh, ls = stats(left)
        rd, rh, rs = stats(right)
        return (ld + rd if product else max(ld, rd)), max(lh, rh) + 1, ls + rs + 1

    degree, depth, size = stats(gen.elt)
    assert depth <= 24 and size <= 95 and coeffs
    assert "n" not in coeffs and coeffs.isdisjoint(prices)
    assert set(params) == {"n"} | coeffs | prices
    if degree > 8:
        issues.append(("degree", degree))
    for name in coeffs:
        if abs(params[name]) > 10**30:
            issues.append(("coefficient", params[name]))
    for name in prices:
        if abs(params[name]) > 1000000:
            issues.append(("parameter", params[name]))
    return issues


def check():
    faults = {"ninth": ("degree", 9), "product": ("degree", 9),
              "leading": ("coefficient", 10**30 + 1),
              "constant": ("coefficient", -(10**30) - 1),
              "credit": ("literal", -1000001), "price": ("parameter", 1000001),
              "negative": ("stop", -1), "length": ("stop", 10**15 + 1)}
    invalid, valid = cases(), positive()
    assert type(invalid) is tuple and len(invalid) == 8 and cases() == invalid
    assert type(valid) is tuple and len(valid) == 2 and positive() == valid
    assert {item[0] for item in invalid} == set(faults)
    assert {item[0] for item in valid} == {"eighth", "boundary"}
    seen = set()
    for item in invalid + valid:
        assert type(item) is tuple
        label, source, params = item[:3]
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in seen
        seen.add(label)
        issues = inspect_case(source, params)
        if label in faults:
            assert len(item) == 3 and issues == [faults[label]], (label, issues)
            continue
        assert len(item) == 4 and not issues and params["n"] <= 100
        expected = item[3]
        assert type(expected) is int
        actual = 0
        if label == "eighth":
            for x in range(params["n"]):
                q = params["curve"] * x * x + params["slope"] * x + params["shift"]
                actual += params["unit"] * x**8 if q <= 0 else params["basic"]
            # The inclusive roots are one and four.
            hand = 2 * (1 + 256 + 6561 + 65536) + 2 * 7
        else:
            assert label == "boundary"
            for x in range(params["n"]):
                q = params["bend"] * x * x + params["slope"] * x + params["offset"]
                actual += params["charge"] - x if q < 0 else -1000000 + x
            # Only position zero earns a positive charge.
            hand = 1000000 - 5 * 1000000 + 15
        assert actual == hand == expected
    bad = {label: (source, params) for label, source, params in invalid}
    good = {label: (source, params) for label, source, params, _ in valid}
    assert bad["ninth"][1] == good["eighth"][1]
    head, factor, tail = bad["ninth"][0].partition("*x")
    assert factor and good["eighth"][0][:len(head)] == head
    assert good["eighth"][0][len(head):] == tail
    assert bad["leading"][0] == good["boundary"][0]
    assert bad["leading"][1] == dict(good["boundary"][1], bend=10**30 + 1)
    print("Checked eight isolated violations and two exact corrected sums")


if __name__ == "__main__":
    check()
