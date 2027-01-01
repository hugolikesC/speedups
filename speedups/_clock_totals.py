"""Count equal labels on two shifted cyclic schedules, without visiting a cycle."""


def _prefix(t, width, period):
    # Signed integral of the periodic indicator for [0, width).
    turns, part = divmod(t, period)
    return turns * width + min(part, width)


def _window(n, a, b, m, u, v):
    # Each full tick of A advances B's time relative to the requested
    # label by a-b. Sum the resulting clipped ramps with four floor sums.
    from .rounded import _solve
    period = m*b
    label, elapsed = divmod(u, a)
    count = 0
    if elapsed:
        first = min(n, a-elapsed)
        start = v-label*b
        count = _prefix(start+first, b, period) - _prefix(start, b, period)
        n -= first
        v += first
        label += 1
    blocks, rest = divmod(n, a)
    slope = a-b
    start = v-label*b
    if rest:
        end = start+slope*blocks
        count += _prefix(end+rest, b, period) - _prefix(end, b, period)
    if not blocks:
        return count
    if not slope:
        return count + blocks * (_prefix(start+a, b, period) - _prefix(start, b, period))

    def ramp(offset):
        # For z = slope*i+offset, q = z//period, sum twice
        # H(z) - z = q*z - period*q*(q+1)/2. The discarded linear
        # terms cancel in the difference of two window lengths.
        weights = (0, 0, 2*offset-period, 0, 2*slope, -period, 0, 0, 0, 0)
        return _solve(blocks, slope, offset, period, weights)

    return count + (ramp(start+a) - ramp(start+a-b) - ramp(start) + ramp(start-b)) // 2


def _events(n, a, b, m, u, v):
    total = i = 0
    while i < n:
        left, right = (i+u)//a, (i+v)//b
        stop = min(n, (left+1)*a-u, (right+1)*b-v)
        if left % m == right % m:
            total += stop-i
        i = stop
    return total


def _check(n, a, b, m, u, v):
    # Use actual changes for short runs. Otherwise cover the entire window
    # with ticks of B, then remove any overhang on either side. Count visits
    # by a different polynomial and a separate floor-sum implementation.
    if n//a + n//b <= 10000:
        return _events(n, a, b, m, u, v)
    from ._rounded_check import oracle
    first, last = v//b, (v+n-1)//b
    length, step, period = last-first+1, b-a, m*a
    origin = first*step+u-v

    def visits(offset):
        # For z = step*i+offset take y = z//period and
        # w = (z+period-a)//period. Their difference indicates that
        # the remainder is at least a. Twice the prefix count is
        # 2*z + (2*z-period)*y - period*y*y
        #     + (2*a-2*z-period)*w + period*w*w.
        lower = (2*offset, 2*step, 2*offset-period, 0, 2*step, -period, 0, 0, 0, 0)
        upper = (0, 0, 2*a-2*offset-period, 0, -2*step, period, 0, 0, 0, 0)
        value = oracle(length, step, offset, period, lower)
        value += oracle(length, step, offset+period-a, period, upper)
        return value // 2

    whole = visits(origin+b) - visits(origin)
    left = _prefix(u-first*a, a, period) - _prefix(origin, a, period)
    right = _prefix(origin+step*(last-first)+b, a, period) - _prefix(u+n-last*a, a, period)
    return whole-left-right


def equal(n, a, b, m, u, v, check):
    if not n:
        return 0
    if check:
        return _check(n, a, b, m, u, v)
    if m == 1:
        return n
    if a < b:
        a, b, u, v = b, a, v, u
    return _window(n, a, b, m, u, v)
