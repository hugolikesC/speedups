"""Compare the cleaning expression with a count of billable services."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def validate_source():
    source = workload.SOURCE
    assert len(source.encode("ascii")) <= 1024 and len(source.splitlines()) == 1
    literal = ast.parse(source, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in direct.body if isinstance(node, ast.Return))
    assert ast.dump(result.value) == ast.dump(literal)

    names = {node.id for node in ast.walk(literal) if isinstance(node, ast.Name)}
    names -= {"sum", "range", "x"}
    assert "n" in names and len(names) <= 64
    assert all(name[0].isalpha() and not keyword.iskeyword(name)
               and not hasattr(builtins, name) for name in names)
    tests = [node.test for node in ast.walk(literal) if isinstance(node, ast.IfExp)]
    assert len(tests) == 3
    conditions = {"end_a*x*x + end_b*x + end_c == 0",
                  "meal_a*x*x + meal_b*x + meal_c <= 0",
                  "wait_a*x*x + wait_b*x + wait_c > 0"}
    assert {ast.dump(node) for node in tests} == {
        ast.dump(ast.parse(text, mode="eval").body) for text in conditions
    }
    return names


def invoice(p):
    # Distinct end cars, a possible single or paired catering section, and
    # the triangular number of cycles beyond the free waiting allowance.
    n = p["n"]
    assert (p["end_a"], p["end_b"], p["end_c"]) == (1, 1 - n, 0)
    assert (p["wait_a"], p["wait_b"]) == (0, 1)
    assert 1 <= -p["wait_c"] <= 4
    assert p["meal_a"] == 1
    # Two identical indices sum to an even number, adjacent ones to an odd one.
    pair_sum = -p["meal_b"]
    first = pair_sum // 2
    last = pair_sum - first
    assert p["meal_c"] == first * last
    if n < 3:
        catering = 0
    else:
        assert 0 < first <= last < n - 1
        catering = 1 + pair_sum % 2
    billed = max(0, n - 1 + p["wait_c"])
    waiting = billed * (billed + 1) // 2
    return (n * p["wash"] + min(n, 2) * p["cab_fee"] + catering * p["cafe_fee"]
            + waiting * p["minutes"] * p["hold_rate"])


def main():
    names = validate_source()
    coefficients = {family + "_" + suffix for family in ("end", "meal", "wait")
                    for suffix in "abc"}

    def parameters(seed, n):
        p = workload.generate(seed, n)
        assert type(p) is dict and p["n"] == n and set(p) == names
        assert p == workload.generate(seed, n)
        for name, value in p.items():
            assert type(name) is str and type(value) is int
            if name != "n":
                assert abs(value) <= (10**30 if name in coefficients else 10**6)
        assert 1 <= -p["wait_c"] <= 4
        return p

    for seed in range(-4, 4):
        for n in range(48):
            p = parameters(seed, n)
            expected = invoice(p)
            actual = workload.direct(p)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)

    hand = dict(n=6, wash=3000, cab_fee=800, cafe_fee=2000, minutes=6, hold_rate=5,
                end_a=1, end_b=-5, end_c=0, meal_a=1, meal_b=-5, meal_c=6,
                wait_a=0, wait_b=1, wait_c=-2)
    assert workload.direct(hand) == invoice(hand) == 3800 + 3000 + 5000 + 5030 + 3060 + 3890

    # No literal iteration over cars for these parameter and arithmetic checks.
    huge = [parameters(seed, 10**15) for seed in range(-12, 12)]
    assert {p["meal_b"] % 2 for p in huge} == {0, 1}
    assert len({invoice(p) for p in huge}) > 1
    print("Source, 384 small invoices, hand charges and large parameters verified.")


if __name__ == "__main__":
    main()
