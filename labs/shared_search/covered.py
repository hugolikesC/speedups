"""Search a finite candidate range from both ends without reassigning a candidate."""
from dataclasses import dataclass
from sys import maxsize


@dataclass(frozen=True)
class Plan:
    """Choose nonoverlapping blocks from the left and right in a weighted order.

    A callback accepts (lo, hi) and returns whether any candidate in [lo, hi)
    matches. Both callbacks must answer the same predicate on the same range.
    Block width doubles after each pair of turns, up to limit. Set first and
    limit equal for fixed-width blocks. Weights control turns, not wall time.
    """
    first: int
    limit: int
    weights: tuple = (1, 1)

    def __post_init__(self):
        if (type(self.first) is not int or type(self.limit) is not int or
                not 1 <= self.first <= self.limit <= maxsize):
            raise ValueError("require 1 <= first <= limit <= sys.maxsize")
        if (type(self.weights) is not tuple or len(self.weights) != 2 or
                any(type(w) is not int or not 0 <= w <= maxsize for w in self.weights)
                or not sum(self.weights)):
            raise ValueError("weights must be two nonnegative integers with positive sum")

    def __call__(self, size, left, right=None):
        if type(size) is not int or not 0 <= size <= maxsize:
            raise ValueError("invalid candidate count")
        if not size:
            return False
        if right is None:
            right = left
        a, b = self.weights
        width, cap = self.first, self.limit
        if size <= width:
            return bool((left if a >= b else right)(0, size))
        total = a+b
        credit = total//2
        lo, hi = 0, size
        grow = False
        while lo < hi:
            if width > hi-lo:
                width = hi-lo
            credit += a
            if credit >= total:
                credit -= total
                if left(lo, lo+width):
                    return True
                lo += width
            else:
                if right(hi-width, hi):
                    return True
                hi -= width
            if grow and width < cap:
                width = min(cap, 2*width)
            grow = not grow
        return False


LOG = Plan(32768, 262144)
ORDER = Plan(256, 4096)
CATALOG = Plan(512, 8192)


def contains(data, token, plan=LOG):
    """Exact substring presence on bytes. Matching may span block boundaries."""
    if len(data) <= plan.first:
        return token in data
    return _contains_blocks(data, token, plan)


def _contains_blocks(data, token, plan):
    overlap = len(token)-1
    n = len(data)-overlap
    if overlap < 0 or n <= plan.first:
        return token in data
    def scan(a,b):
        return data.find(token, a, b+overlap) >= 0

    def from_back(a,b):
        # A suffix hit can terminate early. For interior blocks only
        # membership matters, so reuse the ordinary forward search.
        if b == n:
            return data.rfind(token, a, b+overlap) >= 0
        return scan(a,b)

    return plan(n, scan, from_back)


def direct_inversion(values):
    """Ordinary early-exit loop for nonmonotonic values."""
    it = iter(values)
    prev = next(it, None)
    for x in it:
        if x < prev:
            return True
        prev = x
    return False


def has_inversion(values, plan=ORDER):
    """Is any adjacent pair out of order? Inputs are tuples or lists."""
    n = len(values)-1
    if n <= plan.first:
        return direct_inversion(values)
    return _inversion_blocks(values, n, plan)


def _inversion_blocks(values, n, plan):
    def forward(a,b):
        prev = values[a]
        for x in values[a+1:b+1]:
            if x < prev:
                return True
            prev = x
        return False

    def backward(a,b):
        following = values[b]
        for x in reversed(values[a:b]):
            if following < x:
                return True
            following = x
        return False

    return plan(n, forward, backward)


def intersects(items, selected, plan=CATALOG):
    """Does a list or tuple contain any member of an existing set?"""
    n = len(items)
    if not selected:
        return False
    if n <= plan.first:
        return not selected.isdisjoint(items)
    return _overlap_blocks(items, selected, n, plan)


def _overlap_blocks(items, selected, n, plan):
    return plan(n, lambda a,b: not selected.isdisjoint(items[a:b]))
