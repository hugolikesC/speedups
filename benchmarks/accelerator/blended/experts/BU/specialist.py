"""Weighted Huber loss for a receding subpixel coordinate.

The linear tails need sums of pixel columns. The middle needs only the
weight inside each of at most six symmetric integer bands. A packed cycle
provides both ordinary and linearly weighted remainder sums directly.
"""

# The subpixel divisor divides 32, so the discarded remainders repeat
# every 32 frames. Pack a cycle in base 2**14. Even a dot product with
# weights 1..32 is at most 31*(1+...+32) = 16368, less than one digit.
# Thus shifts by 448 and 434 bits select digits 32 and 31 respectively.
_MASK = (1 << 14) - 1
_ONES = ((1 << 448) - 1) // _MASK
_INDEX = ((31 << 448) - _ONES + 1) // _MASK  # digits 0..31, low first
_REVERSE = 32 * _ONES - _INDEX


def _pixels(n, a, b, d, prefixes, cycle):
    # Sum the unrounded line and subtract the exact remainder sum.
    rem = (n >> 5) * cycle + ((prefixes >> (14 * (n & 31))) & _MASK)
    return (n * (2*b + a*(n-1)) - 2*rem) // (2*d)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, weight, loss = expr
    r = loss[7][1][1] // 2
    # At least 32 frames to the cue, at least 1/4 pixel per frame,
    # and the first focus increase is at frame 15 or later.
    if n <= 4:
        pixels = b // d
        if n > 1:
            pixels += (b+a) // d
        if n > 2:
            pixels += (b+2*a) // d
        if n == 4:
            pixels += (b+3*a) // d
        return r * (2*pixels - n*r)

    start = -weight[5]
    s = -a
    # Positive stride d+a avoids borrowing between lanes. Masking
    # each digit by d-1 takes its remainder since d is a power of two.
    stride = (d+a) * _INDEX
    mask = (d-1) * _ONES
    raw = ((b % d) * _ONES + stride) & mask
    if n <= start+1 and b+a*(n-1) >= r*d:
        # Just one sum. Reduction modulo base minus one adds its digits.
        rem = (raw & ((1 << (14*(n & 31))) - 1)) % _MASK
        if n >= 32:
            rem += (n >> 5) * (raw % _MASK)
        return r * ((n*(2*b+a*(n-1)) - 2*rem)//d - n*r)

    # Multiplication by all ones gives every cycle prefix at once.
    prefixes = (raw * _ONES) << 14
    cycle = (prefixes >> 448) & _MASK

    rising = weight[7]
    cue = -rising[5]
    hold = rising[7]
    release = min(n, -hold[5]) if type(hold) is tuple else n
    extra = cue - start
    bias = extra * (start + cue + 1) // 2
    # Cumulative weight through the exclusive end n.
    if n <= start+1:
        mass = n
    elif n <= cue:
        mass = n + (n-start)*(n-start-1)//2
    else:
        mass = n + extra*release - bias

    # Start at r² per unit weight. For |y|>r add 2*r*(|y|-r).
    # By the cue y is in [1,r], so the positive tail ends by then.
    head = min(n, 1 + (b - (r+1)*d)//s)
    excess = _pixels(head, a, b, d, prefixes, cycle) - r*head
    m = head - start - 1
    if m > 0:
        # Ramp extras are 1..m with m <= 17. In digit 31 of the
        # convolution, remainder i meets weight i+1.
        origin = b + a*start
        rem = (((origin+a) % d) * _ONES + stride) & mask
        rem &= (1 << (14*m)) - 1
        dot = ((rem * _REVERSE) >> 434) & _MASK
        pairs = m*(m+1)//2
        excess += (pairs*(origin-r*d) + a*(pairs*(2*m+1)//3) - dot)//d

    # At y <= -r the ramp has finished. Only release can change weight.
    tail = 1 + (b + (r-1)*d)//s
    if n > tail:
        left = _pixels(tail, a, b, d, prefixes, cycle) + r*tail
        right = _pixels(n, a, b, d, prefixes, cycle) + r*n
        if release == n:
            excess += (extra+1)*(left-right)
        else:
            excess += left-right
            if release > tail:
                middle = _pixels(release, a, b, d, prefixes, cycle)
                excess += extra*(left - middle - r*release)

    result = r*(r*mass + 2*excess)
    # For |y|<r, subtract the odd differences 2*k-1 for |y|<k<=r.
    # Band [lo,hi) ends after the cue. Its start is at most 4*r frames
    # after the cue, since speed is at least 1/4 pixel per frame. Even
    # the earliest release is 36 frames after the cue.
    for k in range(r, 0, -1):
        lo = 1 + (b - k*d)//s
        if lo >= n:
            break
        hi = 1 + (b + (k-1)*d)//s
        if lo >= cue:
            lower = (extra+1)*lo - bias
        elif lo > start:
            lower = lo + (lo-start)*(lo-start-1)//2
        else:
            lower = lo
        if hi >= n:
            upper = mass
        elif hi >= release:
            upper = hi + extra*release - bias
        else:
            upper = (extra+1)*hi - bias
        result -= (2*k-1)*(upper-lower)
    return result
