"""Alternative guarded search planner with a logarithmic scan bound."""
from fractions import Fraction

from fast import expected
from guarded import Guarded, _data, _fixed, _ordered, protect
from weighted import _assemble, _targets


def protect_fast(costs, orders, cap=Fraction(11, 10)):
    """Return a Guarded plan with the same optimal factors as protect().

    Both planners include input validation and lottery construction. Here
    passes counts binary-search feasibility scans plus the final paired scan.
    A tight witness may differ when several subsets certify the optimum.
    """
    p, fav, f, d, cap = _data(costs, orders, cap)
    if not p:
        return protect((), [()], cap)
    ranked = sorted(range(len(p)), key=d.__getitem__)
    fixed = _fixed(p, fav, f, ranked, d, cap)
    a, b = cap.numerator, cap.denominator
    order = tuple(i for i, _ in _ordered(fav, f, ranked, d,
                                        a * fixed.denominator, b * fixed.numerator))
    ratio, witness, passes = expected(p, fav, f, ranked, d, cap)
    x, y = ratio.numerator, ratio.denominator
    scaled = tuple(min(a * y * fi, b * x * di) for fi, di in zip(f, d))
    base, means = _targets(p, scaled, Fraction(1, b*y))
    lottery = _assemble(p, d, ratio, witness, base, means)
    return Guarded(cap, f, d, fixed, order, lottery, passes)
