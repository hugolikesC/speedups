"""Exercise the stadium family with a general small nested-loop interpreter."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(expr, indices):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return indices[expr[1]]
    op, a, b = expr
    x, y = value(a, indices), value(b, indices)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(bounds, expr):
    assert bounds[0][0] <= 8

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        rule = bounds[len(prefix)]
        stop = rule[0] + sum(k * j for k, j in zip(rule[1:], prefix))
        return sum(visit(prefix + (position,)) for position in range(stop))

    return visit(())


def inspect_expr(expr):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0, set()
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        return 1, 1, 1, {expr[1]}
    op, left, right = expr
    assert op in ("+", "-", "*")
    count_a, height_a, degree_a, used_a = inspect_expr(left)
    count_b, height_b, degree_b, used_b = inspect_expr(right)
    degree = degree_a + degree_b if op == "*" else max(degree_a, degree_b)
    return count_a + count_b + 1, max(height_a, height_b) + 1, degree, used_a | used_b


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (n, 0), (2, 0, 1))
    for i, rule in enumerate(bounds):
        assert type(rule) is tuple and len(rule) == i + 1
        assert all(type(x) is int for x in rule)
        assert 0 <= rule[0] <= 10**15 and all(0 <= k <= 8 for k in rule[1:])
    nodes, depth, degree, used = inspect_expr(expr)
    assert nodes <= 63 and depth <= 24 and degree == 1 and used == {0, 1, 2}


def main():
    # The first two rows have walks of 300, 350 and 380, 430, 480 cm.
    # Five spectators in the second section each go another 1800 cm.
    example = generate(0, 2)
    first_section = 300 + 350 + 380 + 430 + 480
    expected = first_section + (first_section + 5 * 1800)
    assert direct(*example) == exhaustive(*example) == expected == 12880

    layouts = set()
    for seed in (*range(-10, 11), -(2**60), 2**80 + 123):
        expression = generate(seed, 0)[1]
        layouts.add(expression)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == expression
            total = direct(*job)
            assert type(total) is int and total == exhaustive(*job)
    assert len(layouts) > 1

    large = generate(-7, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(-7, 1)[1]


if __name__ == "__main__":
    main()
