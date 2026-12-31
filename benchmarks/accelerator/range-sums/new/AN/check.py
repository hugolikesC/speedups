"""Check both the expression tree and the individual delivery loads."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(expr, variables, depth=1):
    assert depth <= 24
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 0, 1
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 2
        variables.add(expr[1])
        return 1, 1
    op, x, y = expr
    assert op in ("+", "-", "*")
    dx, nx = inspect(x, variables, depth + 1)
    dy, ny = inspect(y, variables, depth + 1)
    return dx + dy if op == "*" else max(dx, dy), nx + ny + 1


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    variables = set()
    degree, size = inspect(expr, variables)
    assert degree == 2 and size <= 63 and variables == {0, 1}


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, x, y = expr
    a = evaluate(x, positions)
    b = evaluate(y, positions)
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
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(prefix[j] * row[j + 1] for j in range(len(prefix)))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def delivery_loads(n, expr):
    # Drive each candidate run with all its consignments on board.
    # After the first drop the load falls by one consignment per leg.
    assert n <= 8
    mass = expr[1]
    to_stop_zero = expr[2][2][1]
    spacing = 2 * expr[2][2][2][1]
    total = 0
    for first in range(n):
        for last in range(first, n):
            payload = (last - first + 1) * mass
            total += payload * (to_stop_zero + first * spacing)
            while payload > mass:
                payload -= mass
                total += payload * spacing
    return total


def main():
    # Two 120 kg deliveries at 3 km and 7 km. For the combined run the
    # first 3 km carry 240 kg and the remaining 4 km carry 120 kg.
    hand = generate(0, 2)
    assert direct(*hand) == 120 * 3 + (240 * 3 + 120 * 4) + 120 * 7 == 2400
    assert exhaustive(*hand) == 2400

    patterns = set()
    for seed in (*range(-10, 12), 10**30, -10**24 - 5):
        template = generate(seed, 0)[1]
        patterns.add(template)
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n) and job[1] == template
            validate(job, n)
            result = direct(*job)
            assert type(result) is int
            assert result == exhaustive(*job) == delivery_loads(n, template)
    assert len(patterns) > 1
    largest = generate(813, 10**12)
    validate(largest, 10**12)
    assert largest[1] == generate(813, 1)[1]


if __name__ == "__main__":
    main()
