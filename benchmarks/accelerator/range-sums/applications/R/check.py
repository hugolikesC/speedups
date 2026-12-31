"""Validate the geometry with literal recursion over the supplied expression."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, left, right = expr
    a, b = evaluate(left, positions), evaluate(right, positions)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def enumerate_sum(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(x * c for x, c in zip(prefix, row[1:]))
    assert 0 <= stop <= 8
    return sum(enumerate_sum(bounds, expr, prefix + (i,)) for i in range(stop))


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0, set()
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, {expr[1]}
    op, left, right = expr
    assert op in ("+", "-", "*")
    lnodes, ldepth, ldegree, lvars = shape(left)
    rnodes, rdepth, rdegree, rvars = shape(right)
    degree = ldegree + rdegree if op == "*" else max(ldegree, rdegree)
    return lnodes + rnodes + 1, max(ldepth, rdepth) + 1, degree, lvars | rvars


def job(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    bounds, expr = result
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    nodes, depth, degree, indices = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2 and indices == {0, 1}
    return bounds, expr


def main():
    # Two bays, 2 cm overlap at each edge. Each rectangle needs two sheets.
    width = ("+", ("+", 50, ("*", 5, ("var", 0))), 4)
    height = ("+", ("+", 30, ("*", 3, ("var", 1))), 4)
    example = (((2,), (1, 1)), ("*", 2, ("*", width, height)))
    hand = 2 * (54 * 34 + 59 * 34 + 59 * 37)
    assert direct(*example) == enumerate_sum(*example) == hand == 12050

    formulas = set()
    for seed in (*range(-39, -30), *range(20), 10**25 + 23):
        reference = generate(seed, 0)[1]
        formulas.add(reference)
        previous = 0
        for n in range(9):
            bounds, expr = job(seed, n)
            assert expr == reference
            answer = direct(bounds, expr)
            assert type(answer) is int and answer == enumerate_sum(bounds, expr)
            if n:
                assert answer > previous
            else:
                assert answer == 0
            previous = answer
    assert len(formulas) >= 20
    # Generate and inspect a large shape without evaluating its ranges.
    assert job(41, 10**12)[1] == generate(41, 0)[1]
    print("Passed the worked example, 270 tiny jobs and the generation-only check.")


if __name__ == "__main__":
    main()
