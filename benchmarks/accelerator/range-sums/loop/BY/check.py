"""Check source identity, short sessions and exact extrapolation."""

import ast
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn = next(t for t in tree.body if isinstance(t, ast.FunctionDef) and t.name == "direct")
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    assert isinstance(fn.body[-1], ast.Return)
    expression = parsed.body[0].value
    assert ast.dump(expression) == ast.dump(fn.body[-1].value)
    assert expression.func.id == "sum" and len(expression.args) == 1
    loops = expression.args[0].generators
    assert len(loops) == 3
    assert all(g.iter.func.id == "range" and len(g.iter.args) == 1 and not g.ifs for g in loops)
    assert loops[0].iter.args[0].id == "n"
    indices = {g.target.id for g in loops}
    params = {s.id for s in ast.walk(expression) if isinstance(s, ast.Name)}
    params -= indices | {"range", "sum"}
    assert len(indices) == 3 and len(fn.body) == len(params) + 1
    assert {s.targets[0].id for s in fn.body[:-1]} == params
    for s in fn.body[:-1]:
        assert s.value.value.id == "params" and s.value.slice.value == s.targets[0].id
    return params


def forward_coefficients(seed):
    # For a fixed exercise profile the summand has degree two. Each sum
    # raises degree by at most one since its stop is affine. Six samples
    # therefore determine the polynomial in the number of sessions.
    row = [direct(generate(seed, i)) for i in range(6)]
    coefficients = []
    while row:
        coefficients.append(row[0])
        row = [y - x for x, y in zip(row, row[1:])]
    return coefficients


def check():
    names = check_source()
    # Two visits to the first level take 6000 ms. At the second level
    # ten beats each at 520, 510 and 500 ms take a further 15300 ms.
    example = {"n": 2, "count_in": 2, "bar_beats": 4, "target_ms": 500, "step_ms": 10}
    assert direct(dict(example, n=0)) == specialist(dict(example, n=0)) == 0
    assert direct(dict(example, n=1)) == specialist(dict(example, n=1)) == 3000
    assert direct(example) == specialist(example) == 21300

    profiles = set()
    for seed in range(432):
        n = (17 * seed + 3) % 11
        params = generate(seed, n)
        assert type(params) is dict and params.keys() == names
        assert params == generate(seed, n) and params["n"] == n
        assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
        profiles.add(tuple(params[name] for name in sorted(names - {"n"})))
        answer = specialist(params)
        assert type(answer) is int and answer == direct(params), (seed, n)
    assert len(profiles) == 432

    huge = 0
    for seed in (-19, 0, 1, 16, 83, 425, 99999):
        coefficients = forward_coefficients(seed)
        base = generate(seed, 0)
        for n in (6, 9, 12, 2**37 + 3, 10**12 - 1, 10**12):
            params = generate(seed, n)
            assert params == dict(base, n=n)
            expected = sum(c * comb(n, k) for k, c in enumerate(coefficients))
            if n <= 12:
                assert direct(params) == expected
            else:
                huge += 1
            answer = specialist(params)
            assert type(answer) is int and answer == expected, (seed, n)
    print("Verified", len(profiles), "small profiles and", huge, "large sums")


if __name__ == "__main__":
    check()
