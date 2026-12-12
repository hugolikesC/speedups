"""Only the deterministic half of guarded.protect, with an optional reusable family."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from guarded import _data, _fixed

_DEFAULT = Fraction(11, 10)


def _result(p, fav, f, ranked, d, cap):
    fixed = _fixed(p, fav, f, ranked, d, cap)
    a, b = cap.numerator, cap.denominator
    ac, bc = a*fixed.denominator, b*fixed.numerator
    if not p or a == b:
        return fixed, fav
    if ac > bc:
        return fixed, ranked

    # Merge two queues of integer deadlines. Favorite wins a cross-queue
    # tie. A seen favorite event cannot emit anything, so skip it entirely.
    n = len(p)
    seen = bytearray(n)
    result = []
    k = 0
    j = ranked[0]
    due = bc*d[j]
    for i in fav:
        if seen[i]:
            continue
        limit = ac*f[i]
        while due < limit:
            if not seen[j]:
                seen[j] = 1
                result.append(j)
            k += 1
            if k == n:
                return fixed, tuple(result)
            j = ranked[k]
            due = bc*d[j]
        # The best queue might have emitted i in the loop above.
        if not seen[i]:
            seen[i] = 1
            result.append(i)
    return fixed, tuple(result)


def plan(costs, orders, cap=_DEFAULT):
    """Return (Fraction factor, tuple order), protecting the first complete order."""
    p, fav, f, d, cap = _data(costs, orders, cap)
    ranked = tuple(sorted(range(len(p)), key=d.__getitem__))
    return _result(p, fav, f, ranked, d, cap)


@dataclass(frozen=True, slots=True)
class Prepared:
    """Immutable input snapshot for multiple cap requests. Construct via prepare()."""
    costs: tuple[int, ...]
    favorite: tuple[int, ...]
    favorite_due: tuple[int, ...]
    ranked: tuple[int, ...]
    best: tuple[int, ...]

    def plan(self, cap=_DEFAULT):
        """Compute the deterministic factor and order under a new cap."""
        if type(cap) not in (int, Fraction) or cap < 1:
            raise ValueError("cap must be an integer or Fraction of at least one")
        return _result(self.costs, self.favorite, self.favorite_due, self.ranked, self.best, cap)


def prepare(costs, orders):
    """Validate and rank a complete family once. No output orders are memoized."""
    p, fav, f, d, _ = _data(costs, orders, 1)
    ranked = tuple(sorted(range(len(p)), key=d.__getitem__))
    return Prepared(p, fav, f, ranked, d)
