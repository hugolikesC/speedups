"""Check the application against a general interpreter for small loop nests."""

from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tiny_sum(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def value(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operations[op](value(left, point), value(right, point))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        spec = bounds[len(prefix)]
        stop = spec[0] + sum(a * b for a, b in zip(spec[1:], prefix))
        assert 0 <= stop <= 9
        return sum(visit(prefix + (position,)) for position in range(stop))

    return visit(())


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1)
        return 1, 1, 1, {node[1]}
    op, left, right = node
    assert op in ("+", "-", "*")
    a, h, p, x = shape(left)
    b, k, q, y = shape(right)
    degree = p + q if op == "*" else max(p, q)
    return 1 + a + b, 1 + max(h, k), degree, x | y


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    size, depth, degree, variables = shape(expr)
    assert size <= 63 and depth <= 24 and degree == 1 and variables == {0, 1}
    plus, (combine, horizontal, vertical), base = expr
    assert plus == combine == "+"
    assert horizontal[0] == vertical[0] == "*"
    assert horizontal[2] == ("var", 0) and vertical[2] == ("var", 1)
    assert horizontal[1] in range(480, 681, 20)
    assert vertical[1] in range(280, 401, 20)
    run, rise = horizontal[1] // 2, vertical[1] // 2
    assert base - run - rise in range(20, 121, 10)


def main():
    # With 280 mm run, 160 mm rise and 25 mm reach, the six trips
    # cost 490, 1050, 1370, 1610, 1930 and 2250 mm respectively.
    hand = (((3,), (1, 1)),
            ("+", ("+", ("*", 560, ("var", 0)), ("*", 320, ("var", 1))), 490))
    assert direct(*hand) == tiny_sum(*hand) == 8700

    seeds = (-9531, 1 << 80, *range(24))
    formulas = set()
    for seed in seeds:
        reference = generate(seed, 0)[1]
        formulas.add(reference)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert generate(seed, n) == job and job[1] == reference
            answer = direct(*job)
            assert type(answer) is int and answer == tiny_sum(*job), (seed, n)
    assert len(formulas) > 1

    huge = generate(17, 10**12)
    validate(huge, 10**12)
    assert huge[1] == generate(17, 1)[1]
    print("Checked 234 tiny jobs, the six-tile calculation and generation at a trillion columns.")


if __name__ == "__main__":
    main()
