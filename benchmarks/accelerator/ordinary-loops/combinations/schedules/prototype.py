"""The pre-release unshifted schedule calculation, retained as a timing control."""
from math import gcd


def count(n, a, b, marks):
    divisor = gcd(a, b)
    if marks*((a+b)//divisor) > 200000:
        raise ValueError("too many changes for this prototype")
    return _clocks(n, a, b, marks, a//divisor*b*marks)


def _clocks(n, a, b, marks, period):
    # On each interval between two ticks of the slower hand, its mark
    # is constant. Count the faster hand's visits to this mark using
    # complete revolutions and a clipped final visit.
    slow, fast = max(a, b), min(a, b)
    cycle = marks * fast
    blocks, tail = divmod(n, period)
    limit = period if blocks else tail
    full = extra = 0
    for start in range(0, limit, slow):
        mark = (start // slow) % marks
        shift = mark * fast
        stop = min(start+slow, limit)
        left, part = divmod(start - shift, cycle)
        before = left*fast + min(part, fast)
        right, part = divmod(stop - shift, cycle)
        amount = right*fast + min(part, fast) - before
        full += amount
        if stop <= tail:
            extra += amount
        elif start < tail:
            right, part = divmod(tail - shift, cycle)
            extra += right*fast + min(part, fast) - before
    return blocks*full + extra
