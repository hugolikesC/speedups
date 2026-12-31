"""Check the literal source, small floors and large diagonal counts."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def source_check():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function = next(node for node in module.body
                    if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    expression = parsed.body[0].value
    assert ast.dump(expression) == ast.dump(result.value)
    generator = expression.args[0]
    assert len(generator.generators) == 3
    assert sum(1 for _ in ast.walk(generator.elt)) <= 50


def diagonals(params):
    # Group destinations by travel distance. Counts grow as d+1 through
    # d=n-1, then decrease as 2*n-1-d through d=2*n-2.
    n = params["n"]
    if n == 0:
        return 0

    def prefix(k):
        # Sum trip work and distance times trip work for d in 0..k.
        s1 = k * (k + 1) // 2
        s2 = k * (k + 1) * (2 * k + 1) // 6
        s3 = s1 * s1
        pitch = 2 * params["half_pitch"]
        a = pitch * params["rolling"]
        b = pitch * params["drag"] // 2
        return a * s1 + b * s2, a * s2 + b * s3

    left, left_weighted = prefix(n - 1)
    full, full_weighted = prefix(2 * n - 2)
    return (left + left_weighted + (2 * n - 1) * (full - left)
            - (full_weighted - left_weighted))


def checked_parameters(seed, n):
    params = generate(seed, n)
    assert type(params) is dict and params == generate(seed, n)
    assert set(params) == {"n", "rolling", "half_pitch", "drag"}
    assert all(type(v) is int for v in params.values()) and params["n"] == n
    assert all(0 < params[name] <= 10**6 for name in ("rolling", "half_pitch", "drag"))
    return params


def main():
    source_check()
    # Two one-pitch trips and one two-pitch trip from the staging corner.
    sample = {"n": 2, "half_pitch": 250, "rolling": 30_000, "drag": 100}
    assert direct(sample) == specialist(sample) == 60_150_000
    count = 0
    for seed in range(-5, 19):
        for n in range(10):
            params = checked_parameters(seed, n)
            saved = params.copy()
            literal = direct(params)
            answer = specialist(params)
            assert type(answer) is type(literal) is int
            assert literal == answer == diagonals(params), (params, literal, answer)
            assert params == saved
            count += 1
    assert count >= 180
    for seed, n in ((0, 10**12), (-341, 10**12 - 1), (127, 999_999_999_937)):
        params = checked_parameters(seed, n)
        answer = specialist(params)
        assert type(answer) is int and answer == diagonals(params)
    print(f"Passed {count} small comparisons, one hand calculation and three large checks")


if __name__ == "__main__":
    main()
