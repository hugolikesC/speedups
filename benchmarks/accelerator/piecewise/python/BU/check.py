"""Independent small literal totals and large analytic controls."""

from math import comb
import operator
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
MAX_N = 10**15


def shape(node, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 0
    if node == "x":
        return 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, relation, a, b, c, left, right = node
        assert relation in RELATIONS
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
    else:
        op, left, right = node
        assert op in OPS
    n1, d1 = shape(left, depth + 1)
    n2, d2 = shape(right, depth + 1)
    return 1 + n1 + n2, d1 + d2 if node[0] == "*" else max(d1, d2)


def at(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        return at(yes if RELATIONS[op](a*x*x + b*x + c, 0) else no, x)
    return OPS[node[0]](at(node[1], x), at(node[2], x))


def verify(n, tree, expected=None):
    size, degree = shape(tree)
    assert 0 <= n <= MAX_N and size <= 95 and degree <= 8
    if expected is None:
        assert n <= 100
        expected = sum(at(tree, x) for x in range(n))
    value = solve(n, tree)
    assert type(value) is int and value == expected, (n, tree, expected, value)


def power(node, degree):
    value = 1 if degree == 0 else node
    for _ in range(1, degree):
        value = ("*", value, node)
    return value


def edges():
    tests = (
        (0, 0, 0), (0, 0, -1), (0, 0, 19), (0, 1, 0),
        (0, 3, -12), (0, 3, -13), (0, -5, 15), (0, -5, 14),
        (1, -6, 9), (-1, 6, -9), (1, -7, 12), (-1, 7, -12),
        (1, -9, 14), (-1, 9, -14), (16, -112, 195), (16, -112, 194),
        (4, -24, 35), (-4, 24, -35), (2, -7, 3), (-2, 7, -3),
        (1, 4, -45), (1, 0, 1), (-1, 0, -1), (1, 0, 0),
        (10**30, 0, -1), (10**29, -7*10**29, 10**30),
        (0, -10**30, 10**30), (1, -32, 255),
    )
    count = 0
    for op in RELATIONS:
        for a, b, c in tests:
            node = ("if", op, a, b, c, ("+", 109, power(("+", "x", 2), 3)),
                    ("-", -53, ("*", "x", "x")))
            for n in (0, 1, 4, 9, 17):
                verify(n, node)
                count += 1
        # Exercise an inner decision on a singleton at a nonzero index.
        for index in (1, 6, 11):
            for delta in (-1, 0, 1):
                inner = ("if", op, -1, 2*index, delta-index*index, "x", -4)
                verify(12, ("if", "==", 0, 1, -index, inner, 7))
                count += 1
    return count


def random_checks():
    rng = Random(6103)

    def expression(depth, degree):
        if not depth or rng.randrange(6) == 0:
            if degree and rng.randrange(2):
                return "x"
            return rng.choice((0, -1, 2, -10**6, 10**6, rng.randrange(-30, 31)))
        kind = rng.choice(("if", "if", "if", "*", "+", "-"))
        if kind == "if":
            a = rng.randint(-4, 4)
            b = rng.randint(-50, 50)
            root = rng.randint(-3, 24)
            c = -root * (a*root + b) + rng.choice((0, 0, -1, 1))
            scale = rng.choice((1, 1, 10**23))
            return ("if", rng.choice(tuple(RELATIONS)), scale*a, scale*b, scale*c,
                    expression(depth-1, degree), expression(depth-1, degree))
        left = rng.randint(0, degree) if kind == "*" else degree
        right = degree-left if kind == "*" else degree
        return kind, expression(depth-1, left), expression(depth-1, right)

    for _ in range(420):
        verify(rng.randrange(28), expression(5, 8))
    return 420


def moments(n):
    # Summing (x+1)**(k+1)-x**(k+1) gives n**(k+1).
    values = []
    for k in range(9):
        lower = sum(comb(k+1, j) * v for j, v in enumerate(values))
        values.append((n**(k+1) - lower) // (k+1))
    return values


def large_checks():
    n = MAX_N
    for degree, value in enumerate(moments(n)):
        verify(n, power("x", degree), value)
    # A trailing spike, two neighbouring roots, and an out-of-domain root.
    r = n - 1
    verify(n, ("if", "==", 1, -2*r, r*r, 999999, -2), 999999 - 2*(n-1))
    r = n - 2
    pair = power("x", 8)
    verify(n, ("if", "<=", 1, -2*r-1, r*(r+1), pair, 0), r**8 + (r+1)**8)
    verify(n, ("if", "<", 1, -2*r-1, r*(r+1), pair, 11), 11*n)
    verify(n, ("if", "!=", 1, -n, 0, 13, 17), 13*(n-1) + 17)

    # These irrational roots enclose exactly one integer.
    n -= 19
    k = n // 3
    verify(n, ("if", "<", 4, -8*k, 4*k*k-2, pair, 0), k**8)
    verify(n, ("if", "==", -4, 8*k, 2-4*k*k, 1, 0), 0)

    # A concave quadratic and a linear threshold produce four paid intervals.
    left, middle, right = n//5, n//2, n-37
    a = ("if", ">", -1, left+right, -left*right, ("+", "x", 3), -4)
    b = ("if", "<=", 0, 3, -3*middle-1, ("*", "x", "x"), 5)
    p, q, r = moments(left+1), moments(middle+1), moments(right)
    expected = (-4*p[2] + q[3]-p[3] + 3*(q[2]-p[2])
                + 5*(r[1]-q[1] + 3*(right-middle-1)) - 20*(n-right))
    verify(n, ("*", a, b), expected)
    verify(n, ("-", ("*", a, b), ("*", b, a)), 0)
    shifted = power(("-", "x", 37), 8)
    verify(n, ("if", ">=", -1, left+right, -left*right, shifted, 0),
           moments(right + 1 - 37)[8] - moments(left - 37)[8])

    deep = "x"
    for i in range(23):
        deep = ("if", "!=", 0, 1, -i, deep, -i)
    verify(n, deep, n*(n-1)//2 - 22*23)
    verify(37, deep)
    leaves = [("if", "==", 1, -2*i, i*i, i+7, -2) for i in range(24)]
    while len(leaves) > 1:
        leaves = [("+", v, leaves[i+1]) if i+1 < len(leaves) else v
                  for i, v in enumerate(leaves) if i % 2 == 0]
    assert shape(leaves[0]) == (95, 0)
    verify(n, leaves[0], -48*n + sum(i+9 for i in range(24)))
    verify(29, leaves[0])


if __name__ == "__main__":
    count = edges() + random_checks()
    large_checks()
    print("Passed", count + 2, "literal comparisons and 20 analytic controls")
