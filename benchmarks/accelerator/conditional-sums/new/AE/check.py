"""Compare the literal charges to independently counted pricing bands."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 1024
    source = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert ast.dump(source) == ast.dump(function.body[-1].value)
    names = {p.id for p in ast.walk(source) if isinstance(p, ast.Name)}
    predicates = [p.test for p in ast.walk(source) if isinstance(p, ast.IfExp)]
    assert len(predicates) == 3
    coeffs = set()
    for test in predicates:
        used = {p.id for p in ast.walk(test) if isinstance(p, ast.Name)} - {"x"}
        assert len(used) == 3
        coeffs.update(used)
    return names - {"sum", "range", "x"}, coeffs


def count_band(n, grace, target):
    # Find the first qualifying slot on the rising half using unrounded
    # percentage comparisons. Reflection locates the exclusive right edge.
    low, high = 0, (n + 1) // 2
    while low < high:
        x = (low + high) // 2
        if 100 * x * (n - 1 - x) >= target:
            high = x
        else:
            low = x + 1
    return low, max(0, n - low - max(low, grace))


def independent(seed, n):
    middle = n // 2
    peak = max(1, middle * (n - 1 - middle))
    grace = (1, 2)[seed % 2]
    busy_at = (50, 55, 60, 65)[seed % 4] * peak
    peak_at = (80, 85, 90)[(seed // 4) % 3] * peak
    b, busy_count = count_band(n, grace, busy_at)
    p, peak_count = count_band(n, grace, peak_at + 1)
    cost = max(n - grace, 0) * (10, 15, 20)[seed % 3]
    cost += busy_count * (3 + seed % 5) + peak_count * (5 + seed % 7)
    return cost, b, p


def check():
    names, coeffs = check_source()
    # Ten charged slots, seven busy supplements and five peak supplements.
    assert direct(generate(0, 11)) == 10 * 10 + 7 * 3 + 5 * 5
    # With peak score 30, exactly 18 qualifies for the first supplement
    # and exactly 24 falls short of the second.
    assert direct(generate(2, 12)) == 11 * 20 + 8 * 5 + 4 * 7
    lengths = (0, 1, 2, 3, 4, 6, 8, 9, 10, 11, 12, 17, 32, 49, 50, 80, 96, 10**15)
    for seed in range(-3, 21):
        for n in lengths:
            params = generate(seed, n)
            assert type(params) is dict and params.keys() == names
            assert params == generate(seed, n) and params["n"] == n
            for key, value in params.items():
                assert type(value) is int
                if key != "n":
                    assert abs(value) <= (10**30 if key in coeffs else 1000000)
            expected, b, p = independent(seed, n)
            if n < 100:
                observed = direct(params)
                assert type(observed) is int and observed == expected
                continue
            assert 2 < b < p < n // 2
            for x in (0, 1, 2, b-1, b, p-1, p, n//2, n-p-1, n-p, n-b-1, n-b, n-1):
                free = params["free_a"]*x*x + params["free_b"]*x + params["free_c"]
                busy = params["busy_a"]*x*x + params["busy_b"]*x + params["busy_c"]
                peak = params["peak_a"]*x*x + params["peak_b"]*x + params["peak_c"]
                assert (free < 0) == (x < 1 + seed % 2)
                assert (busy >= 0) == (b <= x < n - b)
                assert (peak > 0) == (p <= x < n - p)


if __name__ == "__main__":
    check()
