"""Check structure and reconstruct each total from literal small loops."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def shape(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    op = expr[0]
    assert type(op) is str
    if op == "var":
        assert len(expr) == 2
        assert type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert op in ("+", "-", "*") and len(expr) == 3
    nl, hl, dl = shape(expr[1], dimensions)
    nr, hr, dr = shape(expr[2], dimensions)
    degree = dl + dr if op == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def evaluate(expr, indices):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return indices[expr[1]]
    left = evaluate(expr[1], indices)
    right = evaluate(expr[2], indices)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    return left * right


def simulate(bounds, expr):
    assert all(row[0] <= 11 for row in bounds)

    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for i, index in enumerate(prefix):
            stop += row[i + 1] * index
        total = 0
        for x in range(stop):
            total += visit(prefix + (x,))
        return total

    return visit(())


def reconstruct(bounds, expr, degree):
    # Each family varies one parameter, possibly in multiple loop stops.
    targets = {row[0] for row in bounds if row[0] >= 10**12}
    assert len(targets) == 1
    target = targets.pop()
    limit = degree + len(bounds)
    samples = []
    for k in range(limit + 2):
        tiny = tuple((k, *row[1:]) if row[0] == target else row for row in bounds)
        samples.append(simulate(tiny, expr))

    # Summing a polynomial up to an affine stop adds at most one degree.
    # The extra sample checks that the next forward difference is zero.
    total = 0
    choose = 1
    for order in range(limit + 1):
        total += choose * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        choose = choose * (target - order) // (order + 1)
    assert samples == [0]
    return total


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    inputs = set()
    for item in batch:
        assert type(item) is tuple and len(item) == 4
        label, bounds, expr, expected = item
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(entry) is int for entry in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= c <= 8 for c in row[1:])
        size, height, degree = shape(expr, len(bounds))
        assert size <= 63 and height <= 24 and degree + len(bounds) == 10
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        actual = reconstruct(bounds, expr, degree)
        assert actual == expected, (label, actual, expected)


if __name__ == "__main__":
    main()
