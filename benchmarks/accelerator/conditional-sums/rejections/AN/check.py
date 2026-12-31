"""Inspect syntax as data and verify the two schedules independently."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024
    assert type(params) is dict and 1 <= len(params) <= 64
    assert type(params["n"]) is int and 0 <= params["n"] <= 10**15
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and not loop.ifs and not loop.is_async
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    stop, = loop.iter.args
    assert isinstance(stop, ast.Name) and stop.id == "n"

    problems = []
    coefficients = set()
    amounts = set()
    tests = []

    def pair(node, op):
        assert isinstance(node, ast.BinOp) and isinstance(node.op, op)
        return node.left, node.right

    def guard(test):
        assert isinstance(test, ast.Compare)
        op, = test.ops
        assert isinstance(op, (ast.Lt, ast.LtE, ast.Eq, ast.NotEq, ast.GtE, ast.Gt))
        right, = test.comparators
        assert isinstance(right, ast.Constant) and type(right.value) is int
        if right.value != 0:
            problems.append("target")
        partial, const = pair(test.left, ast.Add)
        leading, linear = pair(partial, ast.Add)
        slope, index = pair(linear, ast.Mult)
        assert index.id == "x"
        exponent = 0
        while isinstance(leading, ast.BinOp):
            leading, factor = pair(leading, ast.Mult)
            assert factor.id == "x"
            exponent += 1
        if exponent != 2:
            assert exponent == 3
            problems.append("cubic")
        names = (leading.id, slope.id, const.id)
        if len(set(names)) != 3:
            problems.append("alias")
        coefficients.update(names)
        tests.append((names, type(op)))

    def shape(node, nesting=0):
        if isinstance(node, ast.IfExp):
            guard(node.test)
            left = shape(node.body, nesting + 1)
            right = shape(node.orelse, nesting + 1)
            degree = max(left[2], right[2])
        elif isinstance(node, ast.BinOp):
            left, right = shape(node.left, nesting), shape(node.right, nesting)
            if isinstance(node.op, ast.Pow):
                assert node.right.value == 2
                problems.append("power")
                degree = 2 * left[2]
            elif isinstance(node.op, ast.Mult):
                degree = left[2] + right[2]
            else:
                assert isinstance(node.op, (ast.Add, ast.Sub))
                degree = max(left[2], right[2])
        elif isinstance(node, ast.Name):
            if node.id != "x":
                amounts.add(node.id)
            return 1, 1, int(node.id == "x"), nesting
        else:
            if isinstance(node, ast.UnaryOp):
                assert isinstance(node.op, ast.USub)
                node = node.operand
            assert isinstance(node, ast.Constant) and type(node.value) is int
            assert 0 <= node.value <= 1000000
            return 1, 1, 0, nesting
        return (left[0] + right[0] + 1, max(left[1], right[1]) + 1,
                degree, max(left[3], right[3]))

    nodes, depth, degree, nesting = shape(gen.elt)
    assert nodes <= 95 and depth <= 24 and nesting >= 2
    if degree > 8:
        assert degree == 9
        problems.append("degree")
    references = amounts | coefficients
    assert not (params.keys() - references - {"n"})
    missing = references - params.keys()
    if missing:
        assert missing == {"late"} and params["n"] == 7
        problems.append("missing")
    for name in references:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert name not in ("x", "n") and name not in vars(builtins) and not keyword.iskeyword(name)
        if name in missing:
            continue
        value = params[name]
        if type(value) is not int:
            assert type(value) is float and name == "rebate"
            problems.append("fraction")
        elif abs(value) > (10**30 if name in coefficients else 1000000):
            assert value == -(10**30 + 1) and name == "u"
            problems.append("limit")
    assert any(params[triple[0]] != 0 for triple, _ in tests)
    return problems, tests


def check_answers(label, params, tests, expected):
    assert type(expected) is int and params["n"] <= 100
    total = 0
    if label == "band":
        assert tests == [(("a", "b", "c"), ast.LtE), (("d", "e", "f"), ast.Eq),
                         (("g", "h", "k"), ast.Gt)]
        assert tuple(params[key] for key in "abcdefghk") == (1, -8, 12, 1, -8, 16, 1, -6, -7)
        # The band covers 2..6 with a special rebate at 4. Beyond 7
        # the late fee applies. The other three slots use the base fee.
        for slot in range(params["n"]):
            if slot == 4:
                total += params["rebate"]
            elif 2 <= slot <= 6:
                total += 2 * slot + params["fee"]
            elif slot >= 8:
                total += params["late"]
            else:
                total += params["base"]
        assert expected == total == 7 + 9 - 5 + 13 + 15 + 2 * 11 + 3 * 4
    else:
        assert label == "cascade"
        assert tests == [(("p", "q", "r"), ast.Lt), (("s", "t", "u"), ast.Eq)]
        assert tuple(params[key] for key in "pqrstu") == (1, -5, 4, 1, -7, 10)
        # Roots 1 and 4 put the rush tariff at 2 and 3. It takes priority
        # over the inner equality at 2, leaving just the credit at 5.
        for slot in range(params["n"]):
            rate = -2 if slot == 5 else params["basic"]
            if slot in (2, 3):
                rate = params["rush"]
            total += (slot + 1) * rate
        assert expected == total == 2 * 36 + 3 * (3 + 4) - 4 * 6


def check():
    invalid, valid = cases(), positive()
    assert type(invalid) is tuple and len(invalid) == 8
    assert type(valid) is tuple and len(valid) == 2
    labels = set()
    for group, width in ((invalid, 3), (valid, 4)):
        for row in group:
            assert type(row) is tuple and len(row) == width
            label, source, params = row[:3]
            assert type(label) is str and label.isascii() and label.isidentifier()
            assert label.islower() and label not in labels
            labels.add(label)
            errors, tests = inspect_case(source, params)
            if width == 3:
                assert errors == [label], (label, errors)
            else:
                assert not errors
                check_answers(label, params, tests, row[3])


if __name__ == "__main__":
    check()
