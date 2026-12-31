"""Compare syntax data and hand-derived values without running source text."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decode(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and len(params) <= 64
    assert 0 <= params["n"] <= 10**15
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isidentifier()
        assert name[0].isalpha() and name != "x" and not keyword.iskeyword(name)
        assert not hasattr(builtins, name) and type(value) is int

    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    comp, = call.args
    assert isinstance(comp, ast.GeneratorExp)
    loop, = comp.generators
    assert loop.target.id == "x" and not loop.is_async and not loop.ifs
    assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
    stop, = loop.iter.args
    assert stop.id == "n" and not loop.iter.keywords

    used = {"n"}
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    predicate = (
        r"([A-Za-z]\w*)\*x\*x\+([A-Za-z]\w*)\*x\+([A-Za-z]\w*)(<=|>=|==|!=|<|>)0"
    )

    def visit(node):
        if isinstance(node, ast.Name):
            if node.id == "x":
                return "x"
            assert node.id != "n" and abs(params[node.id]) <= 1000000
            used.add(node.id)
            return params[node.id]
        if isinstance(node, (ast.Constant, ast.UnaryOp)):
            text = ast.get_source_segment(source, node)
            assert re.fullmatch(r"-?(0|[1-9][0-9]*)", text)
            assert abs(int(text)) <= 1000000
            return int(text)
        if isinstance(node, ast.BinOp):
            return (arithmetic[type(node.op)], visit(node.left), visit(node.right))
        assert isinstance(node, ast.IfExp) and isinstance(node.test, ast.Compare)
        test = ast.get_source_segment(source, node.test).replace(" ", "")
        match = re.fullmatch(predicate, test)
        assert match
        a, b, c, op = match.groups()
        assert len({a, b, c}) == 3 and "n" not in (a, b, c)
        used.update((a, b, c))
        abc = (params[a], params[b], params[c])
        assert all(abs(k) <= 10**30 for k in abc)
        return ("if", op, *abc, visit(node.body), visit(node.orelse))

    expr = visit(comp.elt)
    assert used == params.keys()
    return params["n"], expr


def inspect_tree(expr, tests):
    if type(expr) is int or (type(expr) is str and expr == "x"):
        return 1, 1, int(expr == "x")
    assert type(expr) is tuple
    if expr[0] == "if":
        assert len(expr) == 7 and all(type(k) is int for k in expr[2:5])
        tests.append(expr[1:5])
    else:
        assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    m, p, d = inspect_tree(expr[-2], tests)
    n, q, e = inspect_tree(expr[-1], tests)
    return 1 + m + n, 1 + max(p, q), d + e if expr[0] == "*" else max(d, e)


def tree_value(expr, x, comparisons):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        condition = comparisons[op]((a * x + b) * x + c, 0)
        return tree_value(yes if condition else no, x, comparisons)
    left = tree_value(expr[1], x, comparisons)
    right = tree_value(expr[2], x, comparisons)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    return left * right


def by_position(label, x):
    # These intervals and isolated points come from factoring the
    # thresholds by hand and simplifying the selected branches.
    h = 10**15
    if label == "six-charges":
        if x in (h - 4, h - 2):
            return 22
        return 11 if x == h - 3 else 56
    if label == "peak-rate":
        return 4*x - 1000000 if x < 2 else (1000001 - x)*x - 5
    if label == "single-slot":
        if x < 9:
            return -x - 3
        return 480 if x == 9 else 72 + 21*x - x*x
    if label == "end-fees":
        return {0: 70, 30: 26}.get(x, 2*x - 9)
    if label == "wear-credit":
        if x in (3, 5):
            return -25 if x == 3 else -441
        return (x*x * (x*x - 4))**2
    if label == "last-shift":
        return 54 - x if x == h - 1 else 66 - 3*x
    if label == "shift-bonus":
        if x <= 3 or x >= 10:
            return 7
        return -15 if x == 5 else 11*x - 70
    assert label == "empty-order"
    return 88 - 16*x


def main():
    comparisons = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
                   "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 4
        label, source, params, expected = entry
        assert re.fullmatch("[a-z]+(-[a-z]+)*", label) and label not in labels
        labels.add(label)
        assert type(expected) is tuple and expected == decode(source, params), label
        n, expr = expected
        assert type(n) is int
        tests = []
        size, depth, degree = inspect_tree(expr, tests)
        assert size <= 95 and depth <= 24 and degree <= 8
        assert any(a != 0 for _, a, _, _ in tests)
        if label == "six-charges":
            assert {test[0] for test in tests} == comparisons.keys()

        if not n:
            # Body-only probes. The empty sum itself has no positions.
            positions = (0, 2, 3)
        elif n <= 32:
            positions = range(n)
        else:
            positions = (*range(12), n // 2, *range(n - 6, n))
        for x in positions:
            assert tree_value(expr, x, comparisons) == by_position(label, x), (label, x)
    print("OK for eight source trees, all six comparisons and independent value probes")


if __name__ == "__main__":
    main()
