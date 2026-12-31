"""Verify tiny layouts by interpreting the supplied expression and ranges."""

import os
import sys
from operator import add, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def literal(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}
    positions = []
    budget = 512

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, a, b = node
        return operations[op](value(a), value(b))

    def walk(level):
        nonlocal budget
        if level == len(bounds):
            return value(expr)
        coefficients = bounds[level]
        stop = coefficients[0]
        for slot, coordinate in enumerate(positions):
            stop += coefficients[slot + 1] * coordinate
        budget -= stop
        assert budget >= 0
        result = 0
        for i in range(stop):
            positions.append(i)
            result += walk(level + 1)
            positions.pop()
        return result

    return walk(0)


def cut_list(seed, count):
    # Construct successive physical rows using only increments.
    assert count <= 8
    quotient, start = divmod(abs(seed), 6)
    quotient, section = divmod(quotient, 5)
    quotient, level = divmod(quotient, 7)
    slope = 1 + quotient % 3
    base = 20 + start
    cuts = []
    for rows in range(1, count + 1):
        height = base
        for width in range(2, rows + 2):
            rod = height
            for _ in range(width):
                cuts.append(rod)
                rod += slope
            height += 10 + level
        base += 3 + section
    return cuts


def main():
    seeds = tuple(range(0, 630, 23)) + (-855, 629, 2**60 + 3)
    examples = 0
    for seed in seeds:
        for count in range(9):
            bounds, expr = generate(seed, count)
            assert (bounds, expr) == generate(seed, count)
            assert bounds == ((count,), (1, 1), (2, 0, 1))
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == literal(bounds, expr) == sum(cut_list(seed, count))
            examples += 1

    # A two-sector model has rows of two, two and three seats.
    assert cut_list(0, 2) == [20, 21, 23, 24, 33, 34, 35]
    assert direct(*generate(0, 2)) == 190
    bounds, expr = generate(629, 10**12)
    assert bounds == ((10**12,), (1, 1), (2, 0, 1))
    assert expr == generate(629, 0)[1]
    assert examples >= 150


if __name__ == "__main__":
    main()
