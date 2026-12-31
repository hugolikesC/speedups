"""Check the cutting loop against an independent tiny range interpreter."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a = evaluate(left, point)
    b = evaluate(right, point)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def reference(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c*x for c, x in zip(row[1:], prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def shape(expr):
    if type(expr) is int:
        assert -10**6 <= expr <= 10**6
        return 1, 1, 0, "integer"
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, expr
    op, x, y = expr
    assert op in ("+", "-", "*")
    m, h, a, s = shape(x)
    n, k, b, t = shape(y)
    degree = a+b if op == "*" else max(a, b)
    return 1+m+n, 1+max(h, k), degree, (op, s, t)


def hand_example():
    bottom = ("+", 75, ("*", 15, ("var", 0)))
    side = ("-", bottom, ("*", 5, ("var", 1)))
    expr = ("*", side, side)
    bounds = ((3,), (1, 1))
    # Sides by column are 75, then 90 and 85, then 105, 100 and 95 mm.
    assert 5625 + 8100 + 7225 + 11025 + 10000 + 9025 == 51_000
    assert reference(bounds, expr) == direct(bounds, expr) == 51_000
    return shape(expr)[3]


def main():
    structure = hand_example()
    samples = 0
    variants = set()
    for seed in (*range(24), -53, 2**120 + 19):
        _, template = generate(seed, 0)
        variants.add(template)
        nodes, depth, degree, pattern = shape(template)
        assert pattern == structure and nodes <= 63 and depth <= 24 and degree == 2
        assert template[1] == template[2]
        size = template[1]
        assert evaluate(size, (1, 0)) > evaluate(size, (1, 1)) > evaluate(size, (0, 0)) > 0
        for n in range(9):
            job = generate(seed, n)
            assert type(job) is tuple and job == generate(seed, n)
            bounds, expr = job
            assert bounds == ((n,), (1, 1)) and expr == template
            result = direct(bounds, expr)
            assert type(result) is int and result == reference(bounds, expr), (seed, n)
            samples += 1
    assert len(variants) > 1

    # Only construct the large workload.
    bounds, expr = generate(17, 10**12)
    assert bounds == ((10**12,), (1, 1)) and expr == generate(17, 1)[1]
    print(f"Passed {samples} tiny comparisons, hand example and large generation check.")


if __name__ == "__main__":
    main()
