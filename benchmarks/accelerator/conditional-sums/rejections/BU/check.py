"""Inspect plain syntax trees and derive both valid invoices by hand."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def inspect(source, params):
    assert type(source) is str and source.isascii() and len(source) < 1024
    assert len(source.splitlines()) == 1
    assert type(params) is dict and len(params) <= 64 and 0 <= params["n"] <= 100
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isidentifier() and name[0].isalpha()
        assert name != "x" and not keyword.iskeyword(name) and not hasattr(builtins, name)
        assert type(value) is int and abs(value) <= 10**6

    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert stop.id == "n"
    expr = gen.elt
    assert isinstance(expr, ast.IfExp)
    names = {node.id for node in ast.walk(expr) if isinstance(node, ast.Name)}
    assert names == (set(params) - {"n"}) | {"x"}
    if "base" in params:
        assert ast.get_source_segment(source, expr.test) == "a*x*x + b*x + c <= 0"
        assert params["a"] != 0
    else:
        assert ast.get_source_segment(source, expr.test) == "p*x*x + q*x + r != 0"
        assert params["p"] != 0

    issues = []
    operators = {ast.Pow: "power", ast.LShift: "shift", ast.FloorDiv: "quotient"}
    for node in ast.walk(expr):
        if isinstance(node, ast.Constant):
            if type(node.value) is bool:
                issues.append("boolean")
            elif type(node.value) is float:
                issues.append("exponent")
            else:
                assert type(node.value) is int and 0 <= node.value <= 10**6
                token = ast.get_source_segment(source, node)
                if token.startswith("0x"):
                    issues.append("hex")
                else:
                    assert token.isdecimal() and token == str(node.value)
        elif isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.UAdd):
                issues.append("plus")
            else:
                assert isinstance(node.op, ast.USub)
                if not isinstance(node.operand, ast.Constant):
                    issues.append("negation")
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in (ast.Add, ast.Sub, ast.Mult):
                issues.append(operators[type(node.op)])
        else:
            assert isinstance(node, (ast.IfExp, ast.Compare, ast.cmpop, ast.Name, ast.Load,
                                     ast.operator, ast.unaryop))
    # The predicate is fixed above. Both branches contain only short
    # arithmetic trees, with at most three multiplication nodes combined.
    terms = [node for branch in (expr.body, expr.orelse) for node in ast.walk(branch)]
    assert len(terms) < 24 and sum(isinstance(t, ast.Mult) for t in terms) <= 3
    return issues


def main():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8 and bad == cases()
    assert type(good) is tuple and len(good) == 2 and good == positive()
    labels = set()
    for corpus, length in ((bad, 3), (good, 4)):
        for item in corpus:
            assert type(item) is tuple and len(item) == length
            label, source, params = item[:3]
            assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
            assert label not in labels
            labels.add(label)
            assert inspect(source, params) == ([label] if length == 3 else [])
    window, credit = good
    assert all(item[2] == window[2] for item in bad[:4])
    assert all(item[2] == credit[2] for item in bad[4:])

    # Independent arithmetic on the known rules. No supplied text is run.
    _, source, p, expected = window
    assert source == "sum((16 + x if a*x*x + b*x + c <= 0 else base) for x in range(n))"
    assert type(expected) is int
    total = sum(16 + i if p["a"]*i*i + p["b"]*i + p["c"] <= 0 else p["base"]
                for i in range(p["n"]))
    assert total == expected == 4 * 9 + 18 + 19 + 20 + 21

    _, source, p, expected = credit
    assert source == "sum((x*x + 2*x - fee if p*x*x + q*x + r != 0 else -2) for x in range(n))"
    assert type(expected) is int
    total = sum(i*i + 2*i - p["fee"] if p["p"]*i*i + p["q"]*i + p["r"] != 0 else -2
                for i in range(p["n"]))
    assert total == expected == -3 + 0 - 2 + 12 - 2 + 32 + 45
    print("Verified eight isolated grammar defects and both corrected sums.")


if __name__ == "__main__":
    main()
