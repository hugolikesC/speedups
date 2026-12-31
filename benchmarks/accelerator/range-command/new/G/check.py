"""Verify the literal comprehension, the five totals and a large extrapolation."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


FIELDS = ("offset", "cage_delta", "case_delta", "bag_delta", "rush_delta")


def check_source():
    assert len(SOURCE.encode("ascii")) <= 800 and len(SOURCE.splitlines()) == 1
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    (fn,) = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    expr = ast.parse(SOURCE).body[0].value
    assert ast.dump(fn.body[-1].value) == ast.dump(expr)
    generator = expr.args[0]
    assert len(generator.generators) == 4
    assert sum(1 for _ in ast.walk(generator.elt)) <= 50
    bound = {g.target.id for g in generator.generators}
    used = {node.id for node in ast.walk(expr) if isinstance(node, ast.Name)}
    assert used - bound - {"sum", "range"} == {"n", *FIELDS}


def compare(params):
    before = params.copy()
    literal = direct(params)
    answer = specialist(params)
    assert params == before
    assert type(literal) is type(answer) is int and literal == answer, (params, literal, answer)


def large_check(params):
    # Each range sum adds at most one degree to the linear charge.
    # The total has degree at most five, so six values determine it.
    values = [direct(dict(params, n=k)) for k in range(7)]
    predicted = 0
    for degree in range(6):
        predicted += values[0] * comb(params["n"], degree)
        values = [y - x for x, y in zip(values, values[1:])]
    assert values == [0]
    result = specialist(params)
    assert type(result) is int and result == predicted, (params, predicted, result)


def main():
    check_source()
    for seed in range(32):
        for n in range(8):
            params = generate(seed, n)
            assert type(params) is dict and params == generate(seed, n)
            assert set(params) == {"n", *FIELDS} and params["n"] == n
            assert all(type(x) is int for x in params.values())
            assert all(abs(params[name]) <= 1_000_000 for name in FIELDS)
            compare(params)

    # Isolate each charge, then check mixed signs and exact cancellation.
    maximum = 10**12
    for field in FIELDS:
        params = dict.fromkeys(FIELDS, 0)
        params[field] = 1
        compare(dict(params, n=6))
        large_check(dict(params, n=maximum))
    large_check(generate(5301, maximum))
    cancel = dict(n=maximum, offset=0, cage_delta=0, case_delta=-1,
                  bag_delta=-1, rush_delta=2)
    large_check(cancel)
    assert specialist(cancel) == 0
    print("Source matched. Passed 261 small comparisons and 7 large identities.")


if __name__ == "__main__":
    main()
