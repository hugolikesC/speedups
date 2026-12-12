"""Small exact oracle for a guarded priority search. Standard library only."""
from fractions import Fraction
from itertools import permutations
from numbers import Rational


def _deterministic(p, f, d, a, b):
    # Every candidate is a complete order, including orders absent from the
    # competing family. Cut off a permutation only when it violates a cap.
    best = None
    for order in permutations(range(len(p))):
        time = 0
        num = den = 1
        for i in order:
            time += p[i]
            if b*time > a*f[i]:
                break
            if time*den > num*d[i]:
                num, den = time, d[i]
        else:
            if best is None or num*best[1] < best[0]*den:
                best = num, den
    return Fraction(*best)  # the favorite always qualifies


def _expected(p, f, d, a, b):
    n = 1 << len(p)
    weight, g, favorite, solo = ([0]*n for _ in range(4))
    num = den = 1
    for mask in range(1, n):
        # Remove the low bit. Appending its block last adds p[i]*weight[mask]
        # to the minimal weighted sum of completion times on this subset.
        bit = mask & -mask
        i = bit.bit_length()-1
        old = mask ^ bit
        weight[mask] = weight[old]+p[i]
        g[mask] = g[old]+p[i]*weight[mask]
        favorite[mask] = favorite[old]+p[i]*f[i]
        solo[mask] = solo[old]+p[i]*d[i]
        # test is the nonempty subset using beta*d. The rest use alpha*f.
        test = mask
        while test:
            x = b*g[mask] - a*favorite[mask ^ test]
            y = b*solo[test]
            if x*den > num*y:
                num, den = x, y
            test = (test-1) & mask
    return Fraction(num, den)


def oracle(costs, orders, alpha):
    """Return (best deterministic beta, best expected beta) as Fractions.

    Each order must list every ID 0..n-1 once. The first is the favorite.
    alpha >= 1 is an integer or Fraction. For the expected formulation,
    both the favorite cap and the objective refer to expected completions.
    The routine is factorial and intended only for small test instances.
    """
    p = tuple(costs)
    if any(type(w) is not int or w <= 0 for w in p):
        raise ValueError("costs must be positive integers")
    if not isinstance(alpha, Rational) or isinstance(alpha, bool) or alpha < 1:
        raise ValueError("alpha must be a rational number at least 1")
    alpha = Fraction(alpha)
    ids = list(range(len(p)))
    f = None
    d = [sum(p)+1]*len(p)
    for order in orders:
        sequence = tuple(order)
        if any(type(i) is not int for i in sequence) or sorted(sequence) != ids:
            raise ValueError("each order must be a full permutation")
        finish = [0]*len(p)
        time = 0
        for i in sequence:
            time += p[i]
            finish[i] = time
            d[i] = min(d[i], time)
        if f is None:
            f = finish
    if f is None:
        raise ValueError("a favorite full order is required")
    args = p, f, d, alpha.numerator, alpha.denominator
    return _deterministic(*args), _expected(*args)
