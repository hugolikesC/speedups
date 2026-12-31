"""Compare the chapter loops with a generic interpreter and boundary triples."""

from itertools import combinations
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, positions):
    if type(node) is int:
        return node
    if node[0] == "var":
        return positions[node[1]]
    op, left, right = node
    return {"+": add, "-": sub, "*": mul}[op](
        evaluate(left, positions), evaluate(right, positions))


def literal(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    constant, *weights = bounds[len(prefix)]
    stop = constant + sum(c * x for c, x in zip(weights, prefix))
    return sum(literal(bounds, expr, prefix + (x,)) for x in range(stop))


def by_boundaries(n, expr):
    # Three distinct boundaries select consecutive nonempty ranges.
    # The middle boundary is the first chapter of the later range.
    _, questions, goals = expr
    total = 0
    for a, b, c in combinations(range(n + 1), 3):
        rows = questions[1] + questions[2][1] * (b - a)
        columns = goals[1] + goals[2][1] * (c - b)
        total += rows * columns
    return total


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    a, b, c = shape(left)
    x, y, z = shape(right)
    return a + x + 1, 1 + max(b, y), c + z if op == "*" else max(c, z)


def validate(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and job == generate(seed, n)
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (1, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2
    return job


def hand_example():
    # One overview question plus two per earlier chapter, one shared
    # goal plus three per later chapter. For three chapters there are
    # two 1-by-1 chapter pairs, one 1-by-2 pair and one 2-by-1 pair.
    bounds = ((3,), (0, 1), (1, 0, 1))
    questions = ("+", 1, ("*", 2, ("+", ("-", ("var", 1), ("var", 2)), 1)))
    goals = ("+", 1, ("*", 3, ("-", ("var", 0), ("var", 1))))
    expr = ("*", questions, goals)
    assert direct(bounds, expr) == literal(bounds, expr) == 2 * 12 + 21 + 20 == 65


def check():
    hand_example()
    cases = 0
    templates = set()
    for seed in (*range(-12, 12), 2**97 + 7):
        template = generate(seed, 0)[1]
        templates.add(template)
        for n in range(9):
            bounds, expr = validate(seed, n)
            assert expr == template
            answer = direct(bounds, expr)
            assert type(answer) is int
            assert answer == literal(bounds, expr) == by_boundaries(n, expr)
            cases += 1
    assert len(templates) > 1 and cases >= 150
    _, large_expr = validate(7, 10**12)
    assert large_expr == generate(7, 1)[1]
    print("Small generated cases checked", cases)


if __name__ == "__main__":
    check()
