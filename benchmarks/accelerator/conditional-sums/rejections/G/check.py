"""Classify this corpus from syntax data and check the two small bills."""

import ast
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases, positive


def same(node, pattern):
    reference = ast.parse(pattern).body[0].value
    return ast.dump(node) == ast.dump(reference)


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert len(source.splitlines()) == 1 and type(params) is dict
    module = ast.parse(source)
    assert len(module.body) == 1
    call = module.body[0].value
    assert isinstance(call, ast.Call) and same(call.func, "sum")
    assert len(call.args) == 1 and not call.keywords
    comp = call.args[0]
    assert isinstance(comp, ast.GeneratorExp) and len(comp.generators) == 1
    fields = {node.id for node in ast.walk(comp) if isinstance(node, ast.Name)}
    assert params.keys() == fields - {"x", "range"}
    assert all(type(key) is str and key.isidentifier() and key[0].isalpha() for key in params)
    assert all(type(v) is int and abs(v) <= 1000000 for k, v in params.items() if k != "n")

    defects = []
    n = params["n"]
    if type(n) is not int:
        assert n is True
        defects.append("flag")
    elif n < 0:
        assert n == -1
        defects.append("negative")
    else:
        assert n <= 100

    loop = comp.generators[0]
    assert not loop.is_async
    target = loop.target
    if isinstance(target, ast.List):
        assert len(target.elts) == 1
        target = target.elts[0]
        defects.append("unpack")
    assert isinstance(target, ast.Name) and target.id == "x"
    if same(loop.iter, "range(n + 1)"):
        defects.append("offset")
    elif same(loop.iter, "range(1, n)"):
        defects.append("start")
    else:
        assert same(loop.iter, "range(n)")

    body = comp.elt
    assert isinstance(body, ast.IfExp)
    if loop.ifs:
        assert len(loop.ifs) == 1 and ast.dump(loop.ifs[0]) == ast.dump(body.test)
        defects.append("filtered")

    if same(body.test, "a*x*x + b*x + c <= 0"):
        assert same(body.body, "3*x + fee") and same(body.orelse, "base")
        assert params == dict(n=8, a=1, b=-7, c=10, fee=4, base=2)
        family = "inband"
    else:
        if same(body.test, "p*x*x + q*x + x == 0"):
            assert "r" not in params
            defects.append("indexterm")
        else:
            assert same(body.test, "p*x*x + q*x + r == 0") and params["r"] == 12
        if same(body.body, "rate - n"):
            defects.append("bodystop")
        else:
            assert same(body.body, "rate - x")
        assert same(body.orelse, "2*x + 1")
        assert (params["p"], params["q"], params["rate"]) == (1, -8, 15)
        assert type(n) is not int or n in (-1, 6)
        family = "endrate"
    return family, defects


def main():
    invalid, corrected = cases(), positive()
    assert type(invalid) is type(corrected) is tuple
    assert len(invalid) == 8 and len(corrected) == 2
    labels = set()
    for entry in invalid + corrected:
        assert type(entry) is tuple
        name = entry[0]
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in labels
        labels.add(name)
    for name, source, params in invalid:
        family, defects = inspect_case(source, params)
        assert defects == [name], (family, name, defects)

    for name, source, params, expected in corrected:
        assert inspect_case(source, params) == (name, [])
        assert type(expected) is int
        if name == "inband":
            # The two roots are inclusive. Four other positions pay two each.
            total = sum(3*x + 4 if 2 <= x <= 5 else 2 for x in range(8))
            assert expected == total == 10 + 13 + 16 + 19 + 4*2
        else:
            # The root at six is excluded. Replace the third odd fee only.
            total = sum(15 - x if x == 2 else 2*x + 1 for x in range(6))
            assert expected == total == 6**2 - 5 + 13
    print("All checks passed.")


if __name__ == "__main__":
    main()
