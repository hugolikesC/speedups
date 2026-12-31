"""Check the expression, its loop interpretation and the individual stop times."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def interpret(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, left, right = expr
    a = interpret(left, positions)
    b = interpret(right, positions)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def exhaustive(bounds, expr):
    assert bounds[0][0] <= 8

    def visit(prefix):
        if len(prefix) == len(bounds):
            return interpret(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(k * i for k, i in zip(row[1:], prefix))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def timetable(size, expr):
    # Start a clock when each rider boards and extend the ride one leg at
    # a time. Charge dwell only when the rider stays on for another leg.
    start = expr[1][2][1]
    increase = 2 * expr[1][2][2][1]
    dwell = expr[2][1]
    total = 0
    for origin in range(size):
        elapsed = 0
        for leg in range(origin, size):
            if leg > origin:
                elapsed += dwell
            elapsed += start + leg * increase
            total += elapsed
    return total


def inspect_tree(expr):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0, set()
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, {expr[1]}
    op, left, right = expr
    assert op in ("+", "-", "*")
    a, b, c, seen_left = inspect_tree(left)
    d, e, f, seen_right = inspect_tree(right)
    degree = c + f if op == "*" else max(c, f)
    return a + d + 1, max(b, e) + 1, degree, seen_left | seen_right


def shape(job, size):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((size,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    nodes, depth, degree, seen = inspect_tree(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2 and seen == {0, 1}


def main():
    # First timetable. Three individual legs take 60, 62 and 64 seconds.
    # The two longer pairs each have one 15-second stop and the full ride two.
    example = generate(0, 3)
    expected = (60 + 62 + 64) + (137 + 141) + 216
    assert direct(*example) == exhaustive(*example) == expected == 680

    layouts = set()
    for seed in (*range(-100, 100), -(2**80), 2**95 + 3):
        expr = generate(seed, 0)[1]
        layouts.add(expr)
        for size in range(9):
            job = generate(seed, size)
            shape(job, size)
            assert job == generate(seed, size) and job[1] == expr
            total = direct(*job)
            assert type(total) is int and total == exhaustive(*job) == timetable(size, expr)
    assert len(layouts) == 200

    large = generate(-19, 10**12)
    shape(large, 10**12)
    assert large[1] == generate(-19, 0)[1]


if __name__ == "__main__":
    main()
