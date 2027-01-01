"""Sum staff time over feasible kiln loads using integer progressions."""

from math import gcd


def _strip(count, top, drop, base, step, mug):
    # At index i the mug count runs from 1 through u = top - i*drop.
    # Twice the time for that column is u * (2*(base + i*step) + mug*(u+1)).
    value = 2 * base + mug * (top + 1)
    if count == 1:
        return top * value
    delta = 2 * step - mug * drop
    linear = count * (count - 1) // 2
    square = linear * (2 * count - 1) // 3
    return (count * top * value + linear * (top * delta - drop * value)
            - square * drop * delta)


def total(params) -> int:
    """Sum mug prefixes for each plate count, then subtract undersized loads.

    This uses the generated weights 0 < mw <= pw < span*mw and span > 1.
    As plates increase, the tightest mug limit moves from stock to mass
    to area, possibly skipping a limit. Flooring preserves that order.
    The mass limit is linear on each of at most five residue classes
    since mw <= 5. Each class needs just the sums of 1, i and i squared.
    """
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    area, span = params["area"], params["span"]
    load, least = params["load"], params["least"]
    mw, pw = params["mw"], params["pw"]
    setup, mug, plate = params["setup"], params["mug"], params["plate"]

    # Both lower bounds on mugs, 1 and least - p, must fit every limit.
    lo = max(1, least - n)
    hi = min(h, (area - 1) // span, (area - least) // (span - 1),
             (load - mw) // pw)
    if pw > mw:
        hi = min(hi, (load - mw * least) // (pw - mw))
    elif load < mw * least:
        return 0
    if lo > hi:
        return 0

    p = lo
    twice = 0
    stock_end = min(hi, (area - n) // span, (load - mw * n) // pw)
    if p <= stock_end:
        endpoints = 2 * setup + plate * (p + stock_end) + mug * (n + 1)
        twice = n * (stock_end - p + 1) * endpoints
        p = stock_end + 1

    # Solve (load - pw*p)/mw <= area - span*p before rounding.
    mass_end = min(hi, (mw * area - load) // (mw * span - pw))
    if p <= mass_end:
        common = gcd(mw, pw)
        jump, drop = mw // common, pw // common
        for start in range(p, min(mass_end + 1, p + jump)):
            count = (mass_end - start) // jump + 1
            top = (load - pw * start) // mw
            twice += _strip(count, top, drop, setup + plate * start,
                            plate * jump, mug)
        p = mass_end + 1

    if p <= hi:
        twice += _strip(hi - p + 1, area - span * p, span,
                        setup + plate * p, plate, mug)

    # Among feasible columns the excluded mug prefix ends at least - p - 1.
    last = min(hi, least - 2)
    if lo <= last:
        twice -= _strip(last - lo + 1, least - lo - 1, 1,
                        setup + plate * lo, plate, mug)
    return twice // 2
