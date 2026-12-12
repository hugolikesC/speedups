"""Exact minimax certificates for eight jobs, overhead 2 and up to three reads.

Run with no arguments to check every fee interval. Pass one or more nonnegative
rational fees, such as 18/49, to print the corresponding optimal mixtures.
"""
from fractions import Fraction as F
from itertools import combinations
from math import comb, prod
import sys


def profiles(n, bound=8):
    if n == 0:
        yield ()
    for size in range(min(n, bound), 0, -1):
        for tail in profiles(n - size, size):
            yield (size,) + tail


ALL = tuple(profiles(8))
HARD = ((8,), (4, 4), (3, 3, 2), (2, 2, 2, 2), (1,) * 8)
A, B, C = F(6, 41), F(57, 203), F(5, 7)
PRICE = F(18, 49)


def miss(shape, j):
    """Probability that j positions drawn without replacement have distinct keys."""
    return F(sum(prod(v) for v in combinations(shape, j)), comb(8, j))


def costs(shape, c):
    """Direct, group, pair test, triple test stopping at the first match."""
    k = len(shape)
    d, g = max(6 - k, 0), max(k - 6, 0)
    a, b = miss(shape, 2), miss(shape, 3)
    return d, g, 2*c + a*d + (1-a)*g, (2+a)*c + b*d + (1-b)*g


def u(c):
    return 360 - 1029*c + 182*c*c


def v(c):
    return 80 - 172*c + 21*c*c


def phase(c):
    if c < 0:
        raise ValueError("the fee must be nonnegative")
    if c <= A:
        return 0
    if c <= B:
        return 1
    if c >= C:
        return 5
    if u(c) >= 0:
        return 2
    return 3 if v(c) >= 0 else 4


def weights(i, c):
    """Policy weights in D,G,P,T order and prior weights in HARD order."""
    if i == 0:
        return (0, 8-c, 0, 14), (0, 0, 0, 14-21*c, 8+20*c)
    if i == 1:
        return (5+3*c, 21+c, 0, 28), (0, 0, 164*c-24, 57-203*c, 21+43*c)
    if i == 2:
        return (54+42*c, 135+49*c, 0, 112), (-114+406*c, 0, 280-532*c, 0, 135+217*c)
    if i == 3:
        return ((864+168*c, 2160-35*c, 378-154*c, 910),
                (192+700*c+252*c*c, -7*u(c), 56*v(c), 0, 2160+1708*c-154*c*c))
    if i == 4:
        return (16, 40, 7, 0), (42*c-12, 35-49*c, 0, 0, 40+7*c)
    return (2, 5, 0, 0), (2, 0, 0, 0, 5)


def plan(fee):
    """Return the optimal policy, matching lower-bound prior and minimax regret."""
    c = F(fee)
    x, y = weights(phase(c), c)
    total = F(sum(x))
    return tuple(w/total for w in x), tuple(w/total for w in y), 2*y[-1]/total


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def slacks(i, c):
    """All expressions are polynomials in the fee of degree at most three."""
    x, y = weights(i, c)
    target = 2*y[-1]
    yield from zip("DGPT", x, strict=True)
    yield from zip((1, 2, 3, 4, 8), y, strict=True)
    yield "mass", sum(x) - 1
    yield "equal+", sum(x) - sum(y)
    yield "equal-", sum(y) - sum(x)
    for shape in ALL:
        yield shape, target - dot(x, costs(shape, c))
    columns = zip(*(costs(shape, c) for shape in HARD), strict=True)
    for tag, column in zip("dgpt", columns, strict=True):
        yield tag, dot(y, column) - target


def nonnegative(values):
    """Four samples at equal spacing give Bernstein coefficients up to positive factors."""
    a, b, c, d = values
    return min(a, 54*b-27*c-15*a+6*d, 54*c-27*b-15*d+6*a, d) >= 0


def grid(left, right):
    return [F((3-j)*left + j*right, 3) for j in range(4)]


def beyond_three(i, c):
    # No prior mass on four pairs here. Only three classes and all singles
    # can survive three different observations. Multiply the cost comparison
    # by 28 times the unnormalized surviving mass.
    _, y = weights(i, c)
    if y[3]:
        raise AssertionError("unexpected four-pair mass")
    return 28*c*y[-1] - 9*(3-c)*y[2]


def bayes(c, prior, budget):
    """Independent backward recursion using unnormalized posterior probabilities."""
    for j in range(budget, -1, -1):
        mass = [w * miss(s, j) for w, s in zip(prior, HARD, strict=True)]
        stop = min(2*mass[-1], dot(mass, (5, 4, 3, 2, 0)))
        # A match permits free stopping with zero route loss under this prior.
        risk = stop if j == budget else min(stop, c*sum(mass) + risk)
    return risk


def verify():
    # Both quadratics decrease up to C. The brackets separate their first roots.
    split = F(3, 8)
    if not (0 < A < B < PRICE < split < F(1, 2) < C and
            u(PRICE) > 0 > u(split) and v(split) > 0 > v(F(1, 2))):
        raise AssertionError("fee breakpoints")
    if len(set(ALL)) != 22 or not set(HARD) <= set(ALL):
        raise AssertionError("profile enumeration")
    # Each rational window contains the complete corresponding fee interval.
    # At and above C both mixtures are constant and extra probes only cost more.
    windows = ((0, A), (A, B), (B, split), (PRICE, F(1, 2)), (split, C), (C, 1))
    # These four slacks change sign in the enclosing window. Verify the exact
    # polynomial identities and use their signs on the actual phase instead.
    special = {(2, "p"): u, (3, 2): lambda c: -7*u(c),
               (3, 3): lambda c: 56*v(c), (4, "t"): lambda c: -v(c)}
    for i, (left, right) in enumerate(windows):
        points = grid(left, right)
        rows = [dict(slacks(i, c)) for c in points]
        if any(len(row) != 38 for row in rows):
            raise AssertionError("missing inequality")
        for key in rows[0]:
            values = [row[key] for row in rows]
            factor = special.get((i, key))
            ok = nonnegative(values) if factor is None else values == [factor(c) for c in points]
            if not ok:
                raise AssertionError((i, key, values))
        if i >= 2 and not nonnegative([beyond_three(i, c) for c in grid(max(PRICE, left), right)]):
            raise AssertionError(("fourth read", i))
    for c in (0, A, F(1, 5), B, F(1, 3), PRICE, split, F(2, 5), F(1, 2), C, 1, 10):
        policy, prior, risk = plan(c)
        if max(dot(policy, costs(s, c)) for s in ALL) != risk or bayes(c, prior, 3) != risk:
            raise AssertionError(("three reads", c))
        if c >= PRICE and bayes(c, prior, 8) != risk:
            raise AssertionError(("unlimited reads", c))
    free = plan(0)[0]
    if max(dot(free, costs(shape, PRICE)) for shape in ALL) != F(10, 7):
        raise AssertionError("unchanged free mixture at 18/49")
    if [plan(c)[2] for c in (0, PRICE, F(1, 2), C)] != [
            F(8, 11), F(3006, 2341), F(29, 21), F(10, 7)]:
        raise AssertionError("example values")


if __name__ == "__main__":
    verify()
    print("Verified six fee intervals and 22 multiplicity profiles")
    print("fee   direct   group   pair   triple   regret")
    for fee in map(F, sys.argv[1:] or ["0", "18/49", "1/2", "5/7"]):
        policy, _, risk = plan(fee)
        print(fee, *policy, risk)
