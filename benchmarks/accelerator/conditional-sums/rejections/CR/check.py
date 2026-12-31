"""Check syntax as data and independently count the two corrected bills."""

import ast
import builtins
import keyword
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases, positive


def inspect_formula(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.startswith("sum(") and source.endswith(" for x in range(n))")
    assert len(source.splitlines()) == 1 and type(params) is dict and len(params) <= 64
    assert type(params["n"]) is int and 0 <= params["n"] <= 100
    module = ast.parse(source)
    assert len(module.body) == 1
    call = module.body[0].value
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 1
    loop = gen.generators[0]
    assert not loop.ifs and not loop.is_async and loop.target.id == "x"
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    assert len(loop.iter.args) == 1 and loop.iter.args[0].id == "n"

    fields, errors, tests = set(), [], []

    def field(name, depth, bound):
        assert name.isascii() and name.isidentifier() and not keyword.iskeyword(name)
        assert name not in ("x", "n")
        if not name[0].isalpha():
            errors.append(("underscore", depth))
        if name in vars(builtins):
            errors.append(("builtin", depth))
        fields.add(name)
        if name not in params:
            errors.append(("missing", depth))
        elif type(params[name]) is bool:
            errors.append(("boolean", depth))
        else:
            assert type(params[name]) is int and abs(params[name]) <= bound

    def visit(node, depth):
        assert depth <= 24
        if isinstance(node, ast.Name):
            if node.id != "x":
                field(node.id, depth, 1000000)
            return 1, int(node.id == "x")
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and node.value >= 0
            if node.value > 1000000:
                errors.append(("oversize", depth))
            return 1, 0
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Name)
            errors.append(("negated", depth))
            return visit(node.operand, depth + 1)
        if isinstance(node, ast.BinOp):
            left, dl = visit(node.left, depth + 1)
            right, dr = visit(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                errors.append(("power", depth))
            elif isinstance(node.op, ast.FloorDiv):
                errors.append(("division", depth))
            else:
                assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
            degree = dl + dr if isinstance(node.op, ast.Mult) else max(dl, dr)
            return 1 + left + right, degree

        assert isinstance(node, ast.IfExp)
        tests.append(ast.dump(node.test))
        names = {v.id for v in ast.walk(node.test) if isinstance(v, ast.Name)} - {"x"}
        assert len(names) == 3
        for name in names:
            field(name, depth, 10**30)
        left, dl = visit(node.body, depth + 1)
        right, dr = visit(node.orelse, depth + 1)
        return 1 + left + right, max(dl, dr)

    count, degree = visit(gen.elt, 1)
    assert count <= 95 and degree <= 8
    assert params.keys() - {"n"} <= fields
    if "a" in fields:
        predicates = ("a*x*x + b*x + c <= 0", "d*x*x + e*x + f == 0")
        assert (params["a"], params["b"], params["c"]) == (1, -4, 3)
        assert (params["d"], params["e"], params["f"]) == (1, -10, 25)
    else:
        predicates = ("p*x*x + q*x + r < 0", "u*x*x + v*x + w != 0")
        assert (params["p"], params["q"], params["r"]) == (1, -6, 8)
        assert (params["u"], params["v"], params["w"]) == (1, -6, 9)
    assert tests == [ast.dump(ast.parse(s).body[0].value) for s in predicates]
    return errors


def main():
    bad, good = cases(), positive()
    assert type(bad) is type(good) is tuple and len(bad) == 8 and len(good) == 2
    labels = set()
    for item in bad + good:
        assert type(item) is tuple
        label = item[0]
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
    for label, source, params in bad:
        defects = inspect_formula(source, params)
        assert len(defects) == 1 and defects[0][0] == label and defects[0][1] >= 8

    for label, source, p, expected in good:
        assert type(expected) is int and not inspect_formula(source, p)
        if label == "packing":
            # The outer band has roots 1 and 3. The double root is 5.
            total = 0
            for x in range(p["n"]):
                amount = p["peak"] if x == 5 else 3 * (x + p["rate_2"])
                extra = p["low"] if 1 <= x <= 3 else 2 * (p["pad"] + amount)
                total += 1 + (x + 1) * (p["base"] + extra)
            assert total == expected == 17 + 11 + 16 + 21 + 201 + 109 + 365
        else:
            # Only index 3 is strictly between 2 and 4. It also makes
            # the inner square zero, so the deepest branch never applies.
            assert label == "rebate"
            total = p["n"] * p["base"] - p["bonus"]
            for x in range(p["n"]):
                if x != 3:
                    total -= (x + 1) * (p["unit"] + 3*x)
            assert total == expected == 178 + 170 + 156 + 155 + 110 + 78
    print("All checks passed.")


if __name__ == "__main__":
    main()
