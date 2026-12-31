"""Check literal ranges and a separate enumeration in seconds."""

from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tiny_sum(bounds, expr):
    operators = {"+": add, "-": sub, "*": mul}

    def term(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operators[op](term(left, point), term(right, point))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return term(expr, prefix)
        spec = bounds[len(prefix)]
        stop = spec[0] + sum(weight * i for weight, i in zip(spec[1:], prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def window_score(n, half_spacing, overlap):
    assert n <= 8
    durations = [120 + 2 * half_spacing * i for i in range(n)]
    total = 0
    for shortest in durations:
        for longest in durations:
            if shortest > longest:
                continue
            target = (shortest + longest) // 2
            for duration in durations:
                if shortest <= duration <= longest:
                    total += (duration - overlap - target) ** 2
    return total


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1, 2)
        return 1, 1, 1, {node[1]}
    op, left, right = node
    assert op in ("+", "-", "*")
    a, h, p, u = shape(left)
    b, k, q, v = shape(right)
    return a + b + 1, max(h, k) + 1, p + q if op == "*" else max(p, q), u | v


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1), (1, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree, variables = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2 and variables == {0, 1, 2}
    assert expr[0] == "*" and expr[1] == expr[2]
    spacing, overlap = expr[1][1][1], expr[1][2]
    assert 1 <= spacing <= 15 and 0 <= overlap <= 12
    return spacing, overlap


def main():
    # At 120 and 130 seconds with a three-second overlap, singleton
    # windows each contribute 9. The wider window contributes 64 and 4.
    displacement = ("-", ("-", ("*", 2, ("var", 1)), ("var", 0)), ("var", 2))
    error = ("-", ("*", 5, displacement), 3)
    example = (((2,), (1, 1), (1, 0, 1)), ("*", error, error))
    assert direct(*example) == tiny_sum(*example) == window_score(2, 5, 3) == 86

    settings = set()
    for seed in (-183, 1 << 96, *range(22)):
        formula = generate(seed, 0)[1]
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n) and job[1] == formula
            spacing, overlap = validate(job, n)
            settings.add((spacing, overlap))
            result = direct(*job)
            assert type(result) is int
            assert result == tiny_sum(*job) == window_score(n, spacing, overlap)
    assert len(settings) > 1
    huge = generate(13, 10**12)
    validate(huge, 10**12)
    assert huge[1] == generate(13, 0)[1]


if __name__ == "__main__":
    main()
