"""Inspect syntax as data and check the two price schedules independently."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def binary(node, operator):
    assert isinstance(node, ast.BinOp) and isinstance(node.op, operator)
    return node.left, node.right


def name(node):
    assert isinstance(node, ast.Name)
    key = node.id
    assert key.isascii() and key[0].isalpha() and key.isidentifier()
    assert key not in ("x", "n") and not keyword.iskeyword(key) and key not in vars(builtins)
    return key


def terms(source):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    stop = loop.iter
    assert isinstance(stop, ast.Call) and stop.func.id == "range" and not stop.keywords
    assert len(stop.args) == 1 and stop.args[0].id == "n"

    # All summands in these fixtures are conditionals with constant leaves.
    # A left-associated sum of k such terms has 4k-1 nodes and depth k+1.
    node = gen.elt
    items = []
    while isinstance(node, ast.BinOp):
        node, term = binary(node, ast.Add)
        items.append(term)
    items.append(node)
    assert 4 * len(items) - 1 <= 95 and len(items) + 1 <= 24
    return reversed(items)


def inspect(source, params):
    assert type(params) is dict and all(type(k) is str for k in params)
    faults = []
    required = {"n"}
    coefficients = set()
    layout = []
    for term in terms(source):
        assert isinstance(term, ast.IfExp)
        test = term.test
        assert isinstance(test, ast.Compare) and len(test.ops) == 1
        assert isinstance(test.ops[0], ast.LtE)
        threshold, = test.comparators
        assert isinstance(threshold, ast.Constant) and type(threshold.value) is int
        if threshold.value != 0:
            faults.append("threshold")
        ab, c = binary(test.left, ast.Add)
        axx, bx = binary(ab, ast.Add)
        ax, x1 = binary(axx, ast.Mult)
        a, x2 = binary(ax, ast.Mult)
        b, x3 = binary(bx, ast.Mult)
        assert all(isinstance(x, ast.Name) and x.id == "x" for x in (x1, x2, x3))
        triple = name(a), name(b), name(c)
        assert len(set(triple)) == 3
        coefficients.update(triple)
        required.update(triple)
        if triple[0] in params:
            assert params[triple[0]] != 0
        branches = []
        for leaf in (term.body, term.orelse):
            if isinstance(leaf, ast.Name):
                key = name(leaf)
                required.add(key)
                branches.append(key)
            else:
                assert isinstance(leaf, ast.Constant) and type(leaf.value) is int
                assert 0 <= leaf.value <= 1000000
                branches.append(leaf.value)
        layout.append((*triple, *branches))

    if not params:
        faults.append("empty")
    elif required != params.keys():
        if required - params.keys():
            assert required - params.keys() == {"sale"} and params["n"] == 1 and params["c"] > 0
            faults.append("unseen")
        if params.keys() - required:
            assert params.keys() - required == {"rebate"}
            faults.append("extra")
    if len(params) > 64:
        assert len(params) == 65 and required == params.keys()
        faults.append("overfull")
    for key, value in params.items():
        if type(value) is not int:
            assert key not in coefficients and type(value) is float
            faults.append("floatprice")
        elif key == "n":
            assert 0 <= value <= 100
        elif key in coefficients:
            if abs(value) > 10**30:
                faults.append("coefficient")
        elif abs(value) > 1000000:
            faults.append("pricebound")
    return faults, layout


def expected(label, params, layout):
    if label == "week":
        assert layout == [("a", "b", "c", "sale", "regular")]
        assert (params["n"], params["a"], params["b"], params["c"]) == (7, 1, -6, 5)
        # The price changes at the roots 1 and 5, both included.
        return sum(params["sale"] if 1 <= day <= 5 else params["regular"] for day in range(7))

    assert label == "capacity" and len(params) == 64 and params["n"] == 15
    assert len(layout) == 13
    for i, term in enumerate(layout, 1):
        a, b, c, discounted, regular = term
        assert (params[a], params[b], params[c]) == (1, -2 * i, i * i - 1)
        if i < 13:
            assert (params[discounted], params[regular]) == (10 + i, 15 + i)
        else:
            assert (discounted, regular) == (7, 0)
    total = 0
    for day in range(15):
        for i in range(1, 13):
            total += i + (10 if abs(day - i) <= 1 else 15)
        if 12 <= day <= 14:
            total += 7
    return total


def main():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8 and bad == cases()
    assert type(good) is tuple and len(good) == 2 and good == positive()
    labels = set()
    for group, width in ((bad, 3), (good, 4)):
        for row in group:
            assert type(row) is tuple and len(row) == width
            label, source, params = row[:3]
            assert type(label) is str and label.isascii() and label.islower()
            assert label.isidentifier() and label not in labels
            labels.add(label)
            faults, layout = inspect(source, params)
            if width == 3:
                assert faults == [label], (label, faults)
            else:
                assert not faults and type(row[3]) is int
                assert row[3] == expected(label, params, layout)


if __name__ == "__main__":
    main()
