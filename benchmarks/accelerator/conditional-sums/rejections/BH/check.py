"""Inspect syntax as data and check both price totals independently."""

import ast
import builtins
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def inspect_case(text, params):
    assert type(text) is str and text.isascii() and len(text) < 1024
    assert text.splitlines() == [text]
    assert type(params) is dict and 0 <= params["n"] <= 100
    assert all(type(k) is str and k.isascii() and k[0].isalpha()
               and k.isidentifier() and not hasattr(builtins, k) for k in params)
    try:
        program = ast.parse(text, mode="eval").body
    except SyntaxError:
        assert text.count("=>") == 1
        assert inspect_case(text.replace("=>", ">="), params) == []
        return ["reversed"]
    assert isinstance(program, ast.Call) and program.func.id == "sum"
    gen, = program.args
    loop, = gen.generators
    assert loop.target.id == "x" and ast.unparse(loop.iter) == "range(n)"
    assert not loop.ifs and not loop.is_async
    names = {v.id for v in ast.walk(gen.elt) if isinstance(v, ast.Name)} - {"x"}
    names.add("n")
    assert params.keys() <= names and len(names) <= 64
    errors = []
    if names != params.keys():
        assert names - params.keys() == {"hb"}
        errors.append("missing")
    coefficients = set()
    tests = [v.test for v in ast.walk(gen.elt) if isinstance(v, ast.IfExp)]
    assert len(tests) == 2
    for test in tests:
        assert isinstance(test, ast.Compare)
        assert all(isinstance(op, (ast.Lt, ast.GtE, ast.Eq)) for op in test.ops)
        if len(test.ops) != 1:
            assert len(test.ops) == 2
            errors.append("chain")
        if any(v.value != 0 for v in test.comparators):
            errors.append("nonzero")
        ordered = sorted((v.col_offset, v.id) for v in ast.walk(test.left)
                         if isinstance(v, ast.Name) and v.id != "x")
        a, b, c = [name for _, name in ordered]
        coefficients.update((a, b, c))
        if len({a, b, c}) != 3:
            errors.append("reused")
        left = ast.unparse(test.left)
        if left != f"{a} * x * x + {b} * x + {c}":
            assert left == f"{a} * x * x * x + {b} * x + {c}"
            errors.append("cubic")
    for key, value in params.items():
        if type(value) is not int:
            assert key in coefficients and value is False
            errors.append("boolean")
        elif abs(value) > (10**30 if key in coefficients else 10**6):
            assert value == -(10**30 + 1)
            errors.append("limit")
    return errors


def check():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    seen = set()
    for entry in bad + good:
        assert type(entry) is tuple
        label = entry[0]
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isidentifier() and label not in seen
        seen.add(label)
    for label, text, params in bad:
        assert inspect_case(text, params) == [label]
    for label, text, p, expected in good:
        assert type(expected) is int and inspect_case(text, p) == []
        total = 0
        if label == "window":
            # (x-2)(x-5) is negative at 3 and 4. Rush applies at 1 and 4.
            assert (p["qa"], p["qb"], p["qc"]) == (1, -7, 10)
            assert (p["ra"], p["rb"], p["rc"]) == (1, -5, 4)
            for x in range(p["n"]):
                total += 4*x + p["setup"] if 2 < x < 5 else p["hold"]
                if x in (1, 4):
                    total += p["rush"]
            assert total == 19 + 23 + 6*2 + 2*3
        else:
            assert label == "gates"
            # The two gate fees replace the base charge at the endpoints.
            assert (p["gate_a"], p["gate_b"], p["gate_c"]) == (1, -6, 0)
            assert (p["ha"], p["hb"], p["hc"]) == (-1, 6, -8)
            for x in range(p["n"]):
                if x in (0, 6):
                    total += p["fee"]
                elif 2 <= x <= 4:
                    total += p["unit"] * (x + 1)
                else:
                    total += p["base"]
            assert total == 2*11 + 3*(3 + 4 + 5) + 2*5
        assert total == expected
    print("Checks passed")


if __name__ == "__main__":
    check()
