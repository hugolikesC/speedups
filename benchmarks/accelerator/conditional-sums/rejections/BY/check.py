"""Inspect syntax as data and verify the two repairs by hand and by counting."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def syntax(text):
    item, = ast.parse(text).body
    assert isinstance(item, ast.Expr)
    return item.value


def guard(node):
    assert isinstance(node, ast.Compare) and len(node.ops) == 1
    assert isinstance(node.ops[0], (ast.Lt, ast.LtE, ast.Eq, ast.NotEq, ast.GtE, ast.Gt))
    assert ast.dump(node.left) == ast.dump(syntax("a*x*x + b*x + c"))
    assert ast.dump(node.comparators[0]) == ast.dump(syntax("0"))


def shape(node, issues):
    if isinstance(node, ast.Name):
        if node.id == "n":
            issues.append("leak")
        return 1, 1, int(node.id == "x")
    if isinstance(node, (ast.UnaryOp, ast.Constant)):
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 10**6
        return 1, 1, 0
    if isinstance(node, ast.Call):
        assert ast.dump(node) == ast.dump(syntax("sum(unit for tray in range(x))"))
        issues.append("inner")
        return 1, 1, 1
    if isinstance(node, ast.IfExp):
        guard(node.test)
        left, right = node.body, node.orelse
        product = False
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
        product = isinstance(node.op, ast.Mult)
    a, b, c = shape(left, issues)
    d, e, f = shape(right, issues)
    return a + d + 1, max(b, e) + 1, c + f if product else max(c, f)


def inspect(source, params, expected):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and type(params) is dict and len(params) <= 64
    call = syntax(source)
    assert isinstance(call, ast.Call) and not call.keywords and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    names = {v.id for v in ast.walk(gen) if isinstance(v, ast.Name) and isinstance(v.ctx, ast.Load)}
    assert names - {"sum", "range", "x"} == params.keys()
    assert params["a"] != 0
    issues = []
    for name, value in params.items():
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
        if name == "n":
            if type(value) is bool:
                issues.append("flag")
            else:
                assert type(value) is int and value <= 10**15
                if value < 0:
                    issues.append("negative")
        else:
            limit = 10**30 if name in ("a", "b", "c") else 10**6
            assert type(value) is int and abs(value) <= limit

    loop = gen.generators[0]
    assert not loop.is_async and loop.target.id == "x"
    if len(gen.generators) != 1:
        extra, = gen.generators[1:]
        assert extra.target.id == "tray" and not extra.ifs and not extra.is_async
        assert ast.dump(extra.iter) == ast.dump(syntax("range(x)"))
        issues.append("repeat")
    if loop.ifs:
        predicate, = loop.ifs
        guard(predicate)
        issues.append("filter")
    if ast.dump(loop.iter) != ast.dump(syntax("range(n)")):
        if ast.dump(loop.iter) == ast.dump(syntax("range(1,n)")):
            issues.append("start")
        else:
            assert ast.dump(loop.iter) == ast.dump(syntax("range(n+1)"))
            issues.append("offset")
    assert any(isinstance(item, ast.IfExp) for item in ast.walk(gen.elt))
    count, depth, degree = shape(gen.elt, issues)
    assert count <= 95 and depth <= 24 and degree <= 8
    assert issues == expected, (issues, expected)
    return gen


def check():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    labels = set()
    forms = {}
    for entry in bad + good:
        assert type(entry) is tuple
        label, source, params = entry[:3]
        assert type(label) is str and label.isascii() and label.islower() and label.isidentifier()
        assert label not in labels
        labels.add(label)
        valid = label in ("multiply", "zeroout")
        assert len(entry) == (4 if valid else 3)
        if valid:
            assert type(entry[3]) is int and 0 <= params["n"] <= 100
        forms[label] = inspect(source, params, [] if valid else [label])

    # The new expressions retain the original prices and conditions.
    mult = forms["multiply"].elt
    assert isinstance(mult.op, ast.Mult) and mult.left.id == "x"
    assert ast.dump(mult.right) == ast.dump(forms["repeat"].elt)
    select = forms["zeroout"].elt
    assert ast.dump(select.test) == ast.dump(forms["filter"].generators[0].ifs[0])
    assert ast.dump(select.body) == ast.dump(forms["filter"].elt)
    assert ast.dump(select.orelse) == ast.dump(syntax("0"))
    assert good[0][2] == bad[0][2] and good[1][2] == bad[1][2]

    p = good[0][2]
    amount = 0
    for x in range(p["n"]):
        charge = p["base"] + x if p["a"] * x * x + p["b"] * x + p["c"] <= 0 else p["fee"]
        for _ in range(x):
            amount += charge
    # The roots are 2 and 3. Start at two per tray and add both upgrades.
    assert amount == good[0][3] == 2 * 21 + 2 * 4 + 3 * 5

    p = good[1][2]
    amount = 0
    for x in range(p["n"]):
        q = p["a"] * x * x + p["b"] * x + p["c"]
        if q:
            amount += p["fee"] + x if q < 0 else p["base"]
    # Omit 1 and 5. The outside indices 0, 6 and 7 pay three each.
    assert amount == good[1][3] == 3 * 3 + 8 + 9 + 10


if __name__ == "__main__":
    check()
