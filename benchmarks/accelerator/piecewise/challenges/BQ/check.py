"""Verify guard intervals by integer extrema and constant pieces by degree."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7
        assert type(node[1]) is str and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(k) is int and abs(k) <= 10**30 for k in node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    nl, dl, pl = dimensions(node[-2])
    nr, dr, pr = dimensions(node[-1])
    degree = pl + pr if node[0] == "*" else max(pl, pr)
    return 1 + nl + nr, 1 + max(dl, dr), degree


def holds(op, value):
    if op == "<":
        return value < 0
    if op == "<=":
        return value <= 0
    if op == "==":
        return value == 0
    if op == "!=":
        return value != 0
    if op == ">=":
        return value >= 0
    assert op == ">"
    return value > 0


def cost(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        return cost(yes if holds(op, a*x*x + b*x + c) else no, x)
    left, right = cost(node[1], x), cost(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def certify_guards(node, first, last):
    """No comparison can change its truth value on this closed integer span."""
    if type(node) is not tuple:
        return
    if node[0] == "if":
        _, op, a, b, c, _, _ = node
        points = (first, last)
        if a:
            floor_vertex = (-b) // (2 * a)
            points += (floor_vertex, floor_vertex + 1)
        values = tuple((a*x + b)*x + c for x in points if first <= x <= last)
        lo, hi = min(values), max(values)
        if op in ("==", "!="):
            assert lo > 0 or hi < 0 or lo == hi == 0
        else:
            assert holds(op, lo) == holds(op, hi)
    certify_guards(node[-2], first, last)
    certify_guards(node[-1], first, last)


def reference(label, n, expr, degree):
    if n <= 37:
        return sum(cost(expr, x) for x in range(n))

    # Proposed boundaries are checked, never assumed. No root finding is needed.
    cuts = {
        "adjacent": (n - 3, n - 1),
        "tangent": (n - 1,),
        "sliver": (n - 2, n - 1),
        "halves": ((n + 1) // 2,),
        "uniform": (),
        "crosscheck": (n // 2 + 8,),
    }
    edges = (0,) + cuts[label] + (n,)
    total = 0
    for start, stop in zip(edges, edges[1:]):
        assert start < stop
        certify_guards(expr, start, stop - 1)
        # A polynomial of degree at most d that agrees with a constant
        # at d+1 distinct arguments is identical to that constant.
        value = cost(expr, start)
        for index in range(start + 1, min(stop, start + degree + 1)):
            assert cost(expr, index) == value, (label, start, index)
        assert cost(expr, stop - 1) == value
        total += (stop - start) * value
    return total


def main():
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8
    labels = set()
    for test in tests:
        assert type(test) is tuple and len(test) == 4
        label, n, expr, expected = test
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 24 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15
        assert type(expected) is int
        nodes, depth, degree = dimensions(expr)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        actual = reference(label, n, expr, degree)
        assert actual == expected, (label, actual, expected)
    assert sum(n >= 10**15 - 1 for _, n, _, _ in tests) >= 3
    assert any(n in (0, 1) for _, n, _, _ in tests)
    print("Passed all eight exact totals and tree constraints.")


if __name__ == "__main__":
    main()
