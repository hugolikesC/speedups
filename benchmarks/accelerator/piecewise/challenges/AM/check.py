"""Audit the input grammar and verify totals by power sums and a short tail."""

import operator
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def validate(tree, tests):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and tree and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in REL
        assert all(type(c) is int and abs(c) <= 10**30 for c in tree[2:5])
        tests.append(tree[1:5])
    else:
        assert op in OPS and len(tree) == 3
    ns, hs, ds = validate(tree[-2], tests)
    nt, ht, dt = validate(tree[-1], tests)
    return 1 + ns + nt, 1 + max(hs, ht), ds + dt if op == "*" else max(ds, dt)


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        branch = yes if REL[op](a * x**2 + b * x + c, 0) else no
        return literal(branch, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def prefix_truth(test, u):
    # Put x = u - t. On the prefix t >= 0. These cases have coefficients
    # of one sign and a nonzero constant, or all three coefficients zero.
    relation, a, b, c = test
    linear = -2 * a * u - b
    constant = a * u**2 + b * u + c
    if constant > 0:
        assert a >= 0 and linear >= 0
    elif constant < 0:
        assert a <= 0 and linear <= 0
    else:
        assert a == linear == 0
    return REL[relation](constant, 0)


def expand(tree, truth):
    if type(tree) is int:
        return [tree]
    if tree == "x":
        return [0, 1]
    if tree[0] == "if":
        return expand(tree[5] if truth[tree[1:5]] else tree[6], truth)
    op, left, right = tree
    p, q = expand(left, truth), expand(right, truth)
    if op == "*":
        out = [0] * (len(p) + len(q) - 1)
        for i, a in enumerate(p):
            for j, b in enumerate(q):
                out[i + j] += a * b
        return out
    p.extend([0] * max(0, len(q) - len(p)))
    for i, b in enumerate(q):
        p[i] = OPS[op](p[i], b)
    return p


def verify(n, tree, tests):
    length = max(0, n - 8)
    total = sum(literal(tree, x) for x in range(length, n))
    if not length:
        return total
    truth = {test: prefix_truth(test, length - 1) for test in tests}
    coefficients = expand(tree, truth)
    powers = []
    for j, coefficient in enumerate(coefficients, 1):
        # Sum the identity (x + 1)**j - x**j and isolate the highest power.
        lower = sum(comb(j, i) * s for i, s in enumerate(powers))
        moment, remainder = divmod(length**j - lower, j)
        assert remainder == 0
        powers.append(moment)
        total += coefficient * moment
    return total


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels, zero_ops = set(), set()
    tiny = nested = maximal = False
    large = 0
    for item in batch:
        assert type(item) is tuple and len(item) == 4
        label, n, tree, expected = item
        assert type(label) is str and 1 <= len(label) <= 12
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        tests = []
        count, depth, degree = validate(tree, tests)
        assert count <= 95 and depth <= 24 and degree <= 8
        ops = {op for op, a, b, c in tests if a == b == c == 0}
        assert ops
        zero_ops.update(ops)
        tiny |= n <= 1
        large += n >= 10**15 - 5
        nested |= len(tests) > 1
        maximal |= (count, depth, degree) == (95, 24, 8)
        actual = verify(n, tree, tests)
        assert actual == expected, (label, actual, expected)
    assert tiny and large >= 3 and nested and maximal and zero_ops == set(REL)
    print("Verified all eight sums and constraints, including all zero comparisons.")


if __name__ == "__main__":
    check()
