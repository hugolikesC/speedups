"""Exact two-read minimax plans for small batches. Standard library, Python 3.10+.

The line envelope uses O(n**2) fractions. See PAIRS.md for the crossing
formula and the distinction between finite optimization and asymptotics.
"""
from fractions import Fraction as F


def constraints(n, overhead):
    # Grouping preferred: use the smallest match probability at fixed k.
    # Direct preferred: use the largest. At a tie neither route costs extra.
    groups, direct = [], []
    for k in range(1, n + 1):
        delta = k + overhead - n
        if delta < 0:
            m, r = divmod(n, k)
            hits = m * (k*(m-1) + 2*r)
            groups.append((-delta, F(hits, n*(n-1))))
        if delta > 0:
            j = n - k
            direct.append((delta, F(j*(j+1), n*(n-1))))
    return groups, direct


def lines(groups, direct):
    """Pairs of slope and intercept in the probability of testing."""
    for loss, p in groups:
        yield loss*(1-p), F(0)
    for loss, p in direct:
        yield loss*p, F(0)
    for a, low in groups:
        for b, high in direct:
            scale = a*b/(a+b)
            yield scale*(high-low), scale


def minimize(affines, fee):
    # Build the upper envelope for x >= 0. Equal slopes arrive in order
    # of increasing intercept, so a later line supersedes the earlier one.
    hull = []
    for slope, intercept in sorted(set(affines)):
        if hull and hull[-1][0] == slope:
            hull.pop()
        while hull:
            prev, height, start = hull[-1]
            crossing = (height-intercept)/(slope-prev)
            if crossing > start:
                break
            hull.pop()
        hull.append((slope, intercept, crossing if hull else F(0)))
    for slope, _, start in hull:
        if slope + 2*fee >= 0:
            return min(start, F(1))
    return F(1)


def plan(n, overhead, fee=0):
    """Return probabilities of immediate grouping and a pair test, then worst regret."""
    H, c = F(overhead), F(fee)
    if type(n) is not int or n < 1 or not 0 <= H <= n or c < 0:
        raise ValueError("need n >= 1, overhead in [0,n] and a nonnegative fee")
    if H == 0 or H >= n-1:
        return F(H == 0), F(0), F(0)
    groups, direct = constraints(n, H)
    x = minimize(lines(groups, direct), c)
    loss = max(slope*x + base for slope, base in lines(groups, direct))
    t = max(F(0), max(1-x*p-loss/a for a, p in groups))
    if t > 1-x or any(t > loss/b-x*p for b, p in direct):
        raise AssertionError("no feasible immediate grouping probability")
    return t, x, loss+2*c*x


def verify():
    # Independent prior on one class, two equal classes or eight singles.
    # On these inputs a match certifies grouping, leaving three pure actions.
    for c in (F(0), F(1, 7), F(2, 7), F(18, 49), F(1, 2), F(5, 7), F(2)):
        t, x, risk = plan(8, 2, c)
        if c < F(2, 7):
            same, fours, unique = 0, (7-7*c)/15, (8+7*c)/15
        elif c < F(5, 7):
            same, fours, unique = (42*c-12)/63, (35-49*c)/63, (40+7*c)/63
        else:
            same, fours, unique = F(2, 7), 0, F(5, 7)
        lower = min(5*same+4*fours, 2*unique, 2*c+F(16, 7)*fours)
        if risk != lower or not 0 <= t <= 1-x <= 1:
            raise AssertionError(("paid pair optimum", c))
    if plan(2, F(1, 2)) != (0, 1, 0):
        raise AssertionError("exact two-key census")
    if plan(8, 2, F(1, 2)) != (F(40, 63), F(1, 9), F(29, 21)):
        raise AssertionError("half-unit price")
    if plan(1, 1) != (0, 0, 0) or plan(9, 0) != (1, 0, 0):
        raise AssertionError("dominant route")


if __name__ == "__main__":
    verify()
    print("fee   group   pair   regret")
    for c in (0, F(2, 7), F(1, 2), F(5, 7)):
        print(c, *plan(8, 2, c))
