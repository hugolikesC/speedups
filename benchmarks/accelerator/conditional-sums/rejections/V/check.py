"""Inspect syntax as data. Check the two schedules with factored quadratics."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def binary(node, operation):
    assert isinstance(node, ast.BinOp) and isinstance(node.op, operation)
    return node.left, node.right


def name(node):
    assert isinstance(node, ast.Name)
    return node.id


def terms(condition, operator):
    assert isinstance(condition, ast.Compare)
    assert len(condition.ops) == len(condition.comparators) == 1
    assert isinstance(condition.ops[0], operator)
    pair, constant = binary(condition.left, ast.Add)
    square, linear = binary(pair, ast.Add)
    product, x2 = binary(square, ast.Mult)
    leading, x1 = binary(product, ast.Mult)
    assert name(x1) == name(x2) == "x"
    slope, x3 = binary(linear, ast.Mult)
    if isinstance(slope, ast.BinOp):
        left, right = binary(slope, ast.Add)
        coefficient = ("+", name(left), name(right))
    else:
        coefficient = name(slope)
    rhs = condition.comparators[0]
    if isinstance(rhs, ast.Constant):
        assert type(rhs.value) is int and rhs.value == 0
        rhs_value = 0
    else:
        rhs_value = name(rhs)
    return name(leading), coefficient, name(constant), name(x3), rhs_value


def inspect(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert 0 < len(source) <= 1024
    assert type(params) is dict and 1 <= len(params) <= 64
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isidentifier()
        assert key[0].isalpha() and not keyword.iskeyword(key)
        assert key != "x" and key not in vars(builtins)
        assert type(value) is int
    assert 0 <= params["n"] <= 100

    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and name(call.func) == "sum" and not call.keywords
    (gen,) = call.args
    assert isinstance(gen, ast.GeneratorExp)
    (clause,) = gen.generators
    assert name(clause.target) == "x" and not clause.ifs and not clause.is_async
    stop = clause.iter
    assert isinstance(stop, ast.Call) and name(stop.func) == "range" and not stop.keywords
    (bound,) = stop.args
    assert name(bound) == "n"
    outer = gen.elt
    assert isinstance(outer, ast.IfExp)
    used = {node.id for node in ast.walk(outer) if isinstance(node, ast.Name)}
    assert "n" not in used and params.keys() == (used - {"x"}) | {"n"}

    base = ("bend", "slope", "shift", "x", 0)
    if isinstance(outer.orelse, ast.IfExp):
        assert name(outer.body) == "cap"
        branch = outer.orelse
        assert name(branch.orelse) == "fee"
        observed = (terms(outer.test, ast.Lt), terms(branch.test, ast.Eq))
        wanted = (base, ("bend", "tail", "bias", "x", 0))
    else:
        branch = outer
        assert name(branch.orelse) == "cap"
        observed = (terms(outer.test, ast.LtE),)
        wanted = (base,)
    amount, fee = binary(branch.body, ast.Add)
    rate, index = binary(amount, ast.Mult)
    assert (name(rate), name(index), name(fee)) == ("rate", "x", "fee")

    # Each rejected schedule differs in one slot or one numeric bound.
    faults = []
    for level, (actual, reference) in enumerate(zip(observed, wanted)):
        for slot, (got, correct) in enumerate(zip(actual, reference)):
            if got != correct:
                faults.append((level, slot, got))
    for key, value in params.items():
        limit = 10**30 if key in {"bend", "slope", "shift", "tail", "bias"} else 10**6
        if abs(value) > limit:
            faults.append(("bound", key, value))
    assert params["bend"] != 0
    return len(observed), faults


def main():
    invalid, valid = cases(), positive()
    assert type(invalid) is type(valid) is tuple
    assert (len(invalid), len(valid)) == (8, 2)
    assert cases() == invalid and positive() == valid
    expected = {
        "leadlinear": (0, 1, "bend"),
        "leadconstant": (1, 2, "bend"),
        "linearconstant": (0, 2, "slope"),
        "indexconstant": (1, 2, "x"),
        "wrongfactor": (0, 3, "rate"),
        "compound": (1, 1, ("+", "tail", "fee")),
        "rightname": (0, 4, "threshold"),
        "overlimit": ("bound", "tail", -(10**30) - 1),
    }
    seen = set()
    for batch, length in ((invalid, 3), (valid, 4)):
        for row in batch:
            assert type(row) is tuple and len(row) == length
            label, source, data = row[:3]
            assert type(label) is str and label.isascii() and label.isidentifier()
            assert label.islower() and label not in seen
            seen.add(label)
            depth, faults = inspect(source, data)
            if length == 3:
                assert faults == [expected[label]]
                if label == "rightname":
                    assert data["threshold"] == 0
                continue
            assert not faults and type(row[3]) is int
            assert (data["cap"], data["rate"], data["fee"]) == (20, 3, 2)
            if label == "straight":
                assert depth == 1 and data["n"] == 8
                assert (data["bend"], data["slope"], data["shift"]) == (1, -5, 6)
                total = 0
                for x in range(8):
                    total += 3*x + 2 if (x-2)*(x-3) <= 0 else 20
                assert total == 6*20 + 8 + 11 == row[3]
            else:
                assert label == "tiered" and depth == 2 and data["n"] == 9
                assert (data["bend"], data["slope"], data["shift"]) == (1, -6, 8)
                assert (data["tail"], data["bias"]) == (-2, 1)
                total = 0
                for x in range(9):
                    if (x-2)*(x-4) < 0:
                        total += 20
                    elif (x-1)*(x-1) == 0:
                        total += 3*x + 2
                    else:
                        total += 2
                assert total == 20 + 5 + 7*2 == row[3]
    assert seen == expected.keys() | {"straight", "tiered"}
    print("Verified eight single violations and two corrected totals.")


if __name__ == "__main__":
    main()
