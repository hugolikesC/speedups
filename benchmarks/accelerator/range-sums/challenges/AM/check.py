"""Check literal simulations and interpolate only the fixed stress families."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def schema(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= x <= 8 for x in row[1:])

    def walk(node):
        if type(node) is int:
            assert -1000000 <= node <= 1000000
            return 1, 1, 0
        assert type(node) is tuple and len(node) in (2, 3)
        assert type(node[0]) is str
        if node[0] == 'var':
            assert len(node) == 2 and type(node[1]) is int
            assert 0 <= node[1] < len(bounds)
            return 1, 1, 1
        op, left, right = node
        assert op in ('+', '-', '*')
        a, h, p = walk(left)
        b, k, q = walk(right)
        return a+b+1, max(h, k)+1, p+q if op == '*' else max(p, q)

    count, depth, degree = walk(expr)
    assert count <= 63 and depth <= 24
    assert degree + len(bounds) == 10
    return count, depth


def simulate(bounds, expr):
    prefix = []
    remaining = 20000

    def value(node):
        if type(node) is int:
            return node
        if node[0] == 'var':
            return prefix[node[1]]
        a = value(node[1])
        b = value(node[2])
        if node[0] == '+':
            return a + b
        if node[0] == '-':
            return a - b
        return a * b

    def descend(i):
        nonlocal remaining
        if i == len(bounds):
            return value(expr)
        row = bounds[i]
        stop = row[0] + sum(coeff * x for coeff, x in zip(row[1:], prefix))
        if stop > remaining:
            raise AssertionError("simulation limit exceeded")
        remaining -= stop
        result = 0
        for x in range(stop):
            prefix.append(x)
            result += descend(i + 1)
            prefix.pop()
        return result

    return descend(0)


def interpolate(samples, target):
    # Lagrange basis at consecutive integer nodes. Each weight is integral
    # since the factors on either side of i give signed binomial coefficients.
    total = 0
    for i, value in enumerate(samples):
        numerator = denominator = 1
        for j in range(len(samples)):
            if i != j:
                numerator *= target - j
                denominator *= i - j
        weight = numerator // denominator
        assert weight * denominator == numerator
        total += value * weight
    return total


def check_large(bounds, expr, expected):
    # Regard every occurrence of the common large stop as the same variable.
    # Each summation at a nonnegative affine stop raises total degree by at
    # most one, including the degree in this new variable. Eleven samples
    # determine the answer since the combined degree limit is ten.
    target = bounds[0][0]
    assert target >= 10**12
    assert all(row[0] <= 8 or row[0] == target for row in bounds)

    def small(n):
        scaled = tuple((n if row[0] == target else row[0],) + row[1:]
                       for row in bounds)
        return simulate(scaled, expr)

    samples = [small(n) for n in range(11)]
    assert interpolate(samples, 11) == small(11)
    assert interpolate(samples, target) == expected


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8 and cases() == entries
    labels = set()
    inputs = set()
    shapes = set()
    depths = set()
    huge = 0
    for item in entries:
        assert type(item) is tuple and len(item) == 4
        label, bounds, expr, expected = item
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        assert type(expected) is int
        labels.add(label)
        shapes.add(schema(bounds, expr))
        depths.add(len(bounds))
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        if max(row[0] for row in bounds) >= 10**12:
            check_large(bounds, expr, expected)
            huge += 1
        else:
            assert simulate(bounds, expr) == expected
    assert huge == 6 and (63, 24) in shapes and depths == {1, 2, 3, 4, 5}
    print("Verified eight boundary cases, including six large families")


if __name__ == '__main__':
    main()
