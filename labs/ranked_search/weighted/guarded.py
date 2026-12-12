"""Exact work guarantees relative to a favorite order and to the best order."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from heapq import merge

from weighted import Lottery, _assemble, _targets


@dataclass(frozen=True)
class Guarded:
    cap: Fraction
    favorite: tuple[int, ...]  # favorite completion time of each block
    best: tuple[int, ...]      # best solo completion time of each block
    deterministic: Fraction
    order: tuple[int, ...]
    lottery: Lottery
    passes: int


def _data(costs, orders, cap):
    p = tuple(costs)
    if any(type(t) is not int or t <= 0 for t in p):
        raise ValueError("block costs must be positive integers")
    if type(cap) not in (int, Fraction) or cap < 1:
        raise ValueError("cap must be an integer or Fraction of at least one")
    n = len(p)
    fav = None
    d = [sum(p) + 1] * n
    for order in orders:
        ids = tuple(order)
        if len(ids) != n:
            raise ValueError("supply complete orders")
        due = [0] * n
        work = 0
        for i in ids:
            if type(i) is not int or not 0 <= i < n or due[i]:
                raise ValueError("supply permutations of block IDs")
            work += p[i]
            due[i] = work
            if work < d[i]:
                d[i] = work
        if fav is None:
            fav, f = ids, tuple(due)
    if fav is None:
        raise ValueError("at least one order is required")
    return p, fav, f, tuple(d), Fraction(cap)


def _fixed(p, fav, f, ranked, d, cap):
    """Largest necessary ratio over unions of two prefixes, in one scan."""
    a, b = cap.numerator, cap.denominator
    present = bytearray(len(p))
    weight = end = 0
    num = den = 1
    for j in ranked:
        if not present[j]:
            present[j] = 1
            weight += p[j]
        while end < len(p):
            i = fav[end]
            new = weight + (0 if present[i] else p[i])
            if new*b <= a*f[i]:
                break
            present[i] = 1
            weight = new
            end += 1
        if weight*den > num*d[j]:
            num, den = weight, d[j]
    return Fraction(num, den)


def _ordered(fav, f, ranked, d, ac, bc):
    """Merge two sorted deadline streams. A tie goes to the favorite."""
    first = ((ac*f[i], 0, i) for i in fav)
    second = ((bc*d[i], 1, i) for i in ranked)
    seen = bytearray(len(d))
    for _, side, i in merge(first, second):
        if not seen[i]:
            seen[i] = 1
            yield i, side


def _expected(p, fav, f, ranked, d, cap):
    """Jump to the zero of the largest violated linear constraint."""
    a, b = cap.numerator, cap.denominator
    beta = Fraction(1)
    witness = fav[:1]
    passes = 0
    while True:
        passes += 1
        x, y = beta.numerator, beta.denominator
        w = g = fixed = slope = deficit = 0
        prefix = []
        for i, side in _ordered(fav, f, ranked, d, a*y, b*x):
            w += p[i]
            g += p[i]*w
            if side:
                slope += p[i]*d[i]
            else:
                fixed += p[i]*f[i]
            gap = y*(b*g - a*fixed) - b*x*slope
            prefix.append(i)
            if gap > deficit:
                deficit = gap
                top, bottom, length = b*g - a*fixed, b*slope, len(prefix)
        if not deficit:
            return beta, witness, passes
        if not bottom:
            raise ArithmeticError("favorite alone should be feasible")
        beta = Fraction(top, bottom)
        witness = tuple(prefix[:length])


def protect(costs, orders, cap=Fraction(11, 10)):
    """Protect the first supplied order. Every supplied order must be complete.

    The deterministic order obeys both bounds on every input. Each bound
    for the randomized plan is in expectation for an input fixed in advance.
    """
    p, fav, f, d, cap = _data(costs, orders, cap)
    if not p:
        empty = Lottery((), (), Fraction(1), (), (), (), (Fraction(1),), (), 1)
        return Guarded(cap, (), (), Fraction(1), (), empty, 0)
    ranked = sorted(range(len(p)), key=d.__getitem__)
    fixed = _fixed(p, fav, f, ranked, d, cap)
    a, b = cap.numerator, cap.denominator
    ac, bc = a*fixed.denominator, b*fixed.numerator
    order = tuple(i for i, _ in _ordered(fav, f, ranked, d, ac, bc))
    ratio, witness, passes = _expected(p, fav, f, ranked, d, cap)
    x, y = ratio.numerator, ratio.denominator
    # Each cap is the lesser of the two limits. Use one common denominator.
    scaled = tuple(min(a*y*fi, b*x*di) for fi, di in zip(f, d))
    base, means = _targets(p, scaled, Fraction(1, b*y))
    lottery = _assemble(p, d, ratio, witness, base, means)
    return Guarded(cap, f, d, fixed, order, lottery, passes)
