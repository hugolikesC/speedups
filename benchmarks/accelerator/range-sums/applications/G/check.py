"""Check the frame catalogue against a general range and expression reader."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, a, b = expr
    x, y = value(a, point), value(b, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def reference(bounds, expr):
    def walk(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(a*x for a, x in zip(row[1:], prefix))
        assert 0 <= stop <= 8
        return sum(walk(prefix + (i,)) for i in range(stop))

    return walk(())


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0, "literal"
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        return 1, 1, 1, expr
    op, left, right = expr
    assert op in ("+", "-", "*")
    m, h, a, x = shape(left)
    n, k, b, y = shape(right)
    degree = a + b if op == "*" else max(a, b)
    return m+n+1, max(h, k)+1, degree, (op, x, y)


def hand_example():
    # A 100 by 150 mm lower window, 5 mm reveal, 15 mm top border.
    # The second size adds 10 mm to both dimensions.
    def rectangle(axis, w, h):
        delta = ("*", 10, ("var", axis))
        return ("*", ("+", w, delta), ("+", h, delta))

    board = rectangle(0, 140, 190)
    top = rectangle(1, 110, 160)
    lower = rectangle(2, 100, 150)
    expr = ("+", ("*", 2, ("-", board, top)), ("*", 1, ("-", board, lower)))
    bounds = ((2,), (1, 1), (1, 0, 1))
    # Board areas 26600 and 30000. Top openings 17600 and 20400.
    # Lower openings 15000 and 17600. Thicknesses 2 and 1 mm.
    contributions = {(0, 0, 0): 29600, (1, 0, 0): 39800,
                     (1, 1, 0): 34200, (1, 1, 1): 31600}
    for point, volume in contributions.items():
        assert value(expr, point) == volume
    assert direct(bounds, expr) == reference(bounds, expr) == 135200
    return shape(expr)[-1]


def main():
    signature = hand_example()
    examples = 0
    for seed in range(-12, 13):
        _, template = generate(seed, 0)
        upper, lower = template[1], template[2]
        board, top, bottom = upper[2][1], upper[2][2], lower[2][2]
        assert board == lower[2][1]
        # Equal indices give the narrowest margins on both sides.
        for axis in (1, 2):
            for s in (0, 7):
                outside, front, back = (value(rect[axis], (s, s, s))
                                        for rect in (board, top, bottom))
                assert 24 <= outside - front <= 70
                assert 4 <= front - back <= 12
        for n in range(9):
            job = generate(seed, n)
            assert type(job) is tuple and job == generate(seed, n)
            bounds, expr = job
            assert bounds == ((n,), (1, 1), (1, 0, 1))
            assert expr == template
            nodes, height, degree, structure = shape(expr)
            assert nodes <= 63 and height <= 24 and degree == 2
            assert structure == signature
            total = direct(bounds, expr)
            assert type(total) is int and total == reference(bounds, expr), (seed, n)
            assert (total > 0) == (n > 0)
            examples += 1
    # Generation only. Never enter the giant loop.
    large_bounds, large_expr = generate(-7, 10**12)
    assert large_bounds == ((10**12,), (1, 1), (1, 0, 1))
    assert large_expr == generate(-7, 2)[1]
    print(f"Passed {examples} tiny comparisons, four hand totals and a large generation check.")


if __name__ == "__main__":
    main()
