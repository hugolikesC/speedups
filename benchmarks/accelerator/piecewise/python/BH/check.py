"""Independent point comparisons and analytic sums at long horizons."""

from pathlib import Path
from random import Random
import operator
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def point(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        branch = RELATIONS[relation](a*x*x + b*x + c, 0)
        return point(yes if branch else no, x)
    op, left, right = expr
    return ARITH[op](point(left, x), point(right, x))


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if expr == "x":
        return 1, 1, 1
    assert type(expr) is tuple
    if expr[0] == "if":
        _, rel, a, b, c, yes, no = expr
        assert rel in RELATIONS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
    else:
        assert expr[0] in ARITH and len(expr) == 3
    left, lh, ld = shape(expr[-2])
    right, rh, rd = shape(expr[-1])
    return 1+left+right, 1+max(lh, rh), ld+rd if expr[0] == "*" else max(ld, rd)


def confirm(n, expr, want=None):
    count, depth, degree = shape(expr)
    assert count <= 95 and depth <= 24 and degree <= 8 and 0 <= n <= 10**15
    if want is None:
        assert n <= 50
        want = sum(point(expr, x) for x in range(n))
    got = solve(n, expr)
    assert type(got) is int and got == want, (n, expr, got, want)


def product(values):
    if len(values) == 1:
        return values[0]
    k = len(values) // 2
    return "*", product(values[:k]), product(values[k:])


def random_tree(rng, level, degree):
    if not level or rng.randrange(8) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((0, 1, -1, -1000000, 1000000, rng.randint(-30, 30)))
    op = rng.choice(("+", "-", "*", "if", "if"))
    p = q = degree
    if op == "*":
        p = rng.randrange(degree+1)
        q -= p
    left = random_tree(rng, level-1, p)
    right = random_tree(rng, level-1, q)
    if op != "if":
        return op, left, right
    a = rng.choice((-3, -1, 0, 1, 2))
    r, s = rng.randint(-5, 38), rng.randint(-5, 38)
    b = -a*(r+s) if a else rng.randint(-4, 4)
    c = a*r*s + rng.choice((-2, 0, 0, 1)) if a else rng.randint(-20, 20)
    return "if", rng.choice(tuple(RELATIONS)), a, b, c, left, right


def small_cases():
    rng = Random(1704)
    total = 0
    for trial in range(600):
        confirm(trial % 37, random_tree(rng, 4, 8))
        total += 1
    tests = (
        (0, 0, 0), (0, 0, -1), (0, 0, 1), (0, 2, -5), (0, -3, 9),
        (1, -8, 16), (-1, 8, -16), (1, -7, 12), (1, -7, 10),
        (1, -11, 0), (-1, 20, -99), (4, -28, 48), (6, -17, 10),
        (25, -125, 154), (2, -9, 12), (-3, -15, -17),
        (10**30, -10**30, 0), (1, -10**30, 10**30),
    )
    for relation in RELATIONS:
        for a, b, c in tests:
            u = ("if", relation, a, b, c, ("-", 3, "x"), -11)
            v = ("if", "!=", 1, -10, 21, -7, ("+", 5, "x"))
            for n in (0, 1, 4, 11, 19):
                confirm(n, ("*", u, v))
                total += 1
    for degree in range(1, 9):
        p = product((("-", "x", 8),) * degree)
        for rel in RELATIONS:
            confirm(43, ("if", rel, 1, -32, 135, p, ("-", 0, p)))
            total += 1
    return total


def large_cases():
    n = 10**15
    # Consecutive eighth powers telescope.
    confirm(n, ("-", product((("+", "x", 1),)*8), product(("x",)*8)), n**8)

    # Two consecutive exact roots at the end of a large domain.
    p, q = n-3, n-2
    confirm(n-1, ("if", "==", 1, -p-q, p*q, ("*", "x", "x"), -5),
            p*p + q*q - 5*(n-3))

    # A downward parabola with half-integer roots l+1/2 and r-1/2.
    l, r = n//6, n//3
    width = r-l-1
    expr = ("if", ">=", -4, 4*(l+r), -(2*l+1)*(2*r-1), ("+", ("*", 3, "x"), 7), -4)
    confirm(n, expr, -4*n + 11*width + 3*(l+r)*width//2)

    # Two exceptions inside the support of a strict linear inequality.
    stop = n-7
    cut = stop//2
    p, q = cut+1, stop-1
    left = ("if", "<", 0, -1, cut, "x", 0)
    right = ("if", "!=", 1, -p-q, p*q, 2, -3)
    confirm(stop, ("*", left, right), (p+q)*(q-p+1) - 5*(p+q))

    # A 95-node tree with a single nonzero point and enormous coefficients.
    p = n-2
    body = product(("x",)*8 + (-1000000,)*39)
    confirm(n, ("if", ">=", -1, 2*p, -p*p, body, 0), p**8 * (-1000000)**39)

    # Identically zero test containing another test without real roots.
    expr = ("if", "==", 0, 0, 0, ("if", "<", 1, 0, 10**30, 7, ("*", "x", "x")), -81)
    confirm(n, expr, n*(n-1)*(2*n-1)//6)

    # Three points between irrational roots at a large coordinate.
    p = n-10
    confirm(n, ("if", "<", 1, -2*p, p*p-2, "x", 0), 3*p)

    # Two roots in the same open unit interval enclose no integer.
    p = n//6
    confirm(n, ("if", "<=", 25, -50*p-25, (5*p+1)*(5*p+4), 17, -3), -3*n)

    # The two branches cancel outside their overlap. Inside it, summing
    # the difference of consecutive powers leaves only the endpoints.
    l, r = n//5, n-12
    earlier = product(("x",)*6)
    later = product((("+", "x", 1),)*6)
    first = ("if", ">=", 0, 1, -l, later, earlier)
    second = ("if", "<", 0, 1, -r, earlier, later)
    confirm(n, ("-", first, second), r**6 - l**6)

    # All 48 leaves attain the allowed magnitude with a negative product.
    confirm(n, product((-1000000,) + (1000000,)*47), -n * 10**288)


if __name__ == "__main__":
    count = small_cases()
    large_cases()
    print(f"Verified {count} literal comparisons and ten analytic totals")
