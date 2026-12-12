"""Three exact monoids. Composition evaluates earlier records first."""
from __future__ import annotations

from operator import add
from typing import NamedTuple

MOD = 1_000_000_007


def affine(record):
    a, b = record
    return a % MOD, b % MOD


def compose(left, right):
    # right(left(x)) in the ring of integers modulo MOD.
    a, b = left
    c, d = right
    return a*c % MOD, (b*c+d) % MOD


def affine_fold(values):
    """Specialized baseline with no intermediate per-pair tuple allocations."""
    a, b = 1, 0
    p = MOD
    for c, d in values:
        a = a*c % p
        b = (b*c+d) % p
    return a, b


def segment(x):
    best = x if x > 0 else 0
    return x, best, best, best


def append_segment(left, right):
    # Total, best prefix, best suffix, best contiguous sum. Permit emptiness.
    a, p, s, best = left
    b, q, t, other = right
    return a+b, max(p, a+q), max(t, s+b), max(best, other, s+q)


def kadane(values):
    """Single scan returning the complete four-field summary."""
    total = prefix = least = best = 0
    for x in values:
        total += x
        if total > prefix:
            prefix = total
        if total < least:
            least = total
        elif total - least > best:
            best = total - least
    return total, prefix, total-least, best


class Operation(NamedTuple):
    name: str
    combine: object
    identity: object
    project: object
    specialized: object


AFFINE = Operation("affine", compose, (1, 0), affine, affine_fold)
SEGMENT = Operation("max_subarray", append_segment, (0, 0, 0, 0), segment, kadane)
SUM = Operation("sum", add, 0, None, sum)
OPERATIONS = (AFFINE, SEGMENT, SUM)
