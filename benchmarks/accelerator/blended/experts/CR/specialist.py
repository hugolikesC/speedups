"""Exact squared error for the geared countdown and its optional bell.

Separate the polls before either hand stops from the short interval
with one running hand. Comparing the hands cancels most of the motion.
The remaining drift is only one or two centiseconds per poll.
"""

from math import isqrt


def _stride(m, speed, shift, odd):
    """Sum k*(k-odd) for k = floor((speed*j+shift)/5), j from 0 to m-1."""
    start, bias = divmod(shift, speed)
    q, r = divmod(m + start, 5)
    z = speed*q
    # Each block of five starts at speed times the block number.
    answer = 5*speed*q*(q-1)*(speed*(2*q-1) - 3*odd)//6 + r*z*(z-odd)
    if speed == 2:
        # The last 2+bias entries in each block are one higher.
        # Raising k by one adds 2*k+1-odd to its contribution.
        answer += (2+bias)*q*(z-1-odd)
        if r + bias > 3:
            answer += (r+bias-3)*(2*z+1-odd)
    # The skipped initial terms all vanish. Only start = -1 adds a
    # preceding k = -1 in the even case, whose square is one.
    return answer + (start < 0)


def _together(m, pulse, drift, phase):
    # Reversing the sign of an integer floor replaces its numerator t
    # by 9-t. The squared error then uses a positive drift in either case.
    if drift < 0:
        drift, phase = -drift, 9-phase
    if pulse == 20:
        # Error in tenths advances by one every 10/drift polls.
        period = 10 // drift
        start = phase // drift
        q, r = divmod(m + start, period)
        return 100 * (period*q*(q-1)*(2*q-1)//6 + r*q*q + (start < 0))

    # A 25-centisecond pulse leaves a half-tick at odd polls.
    # For x = 2*j or 2*j+1 the errors are 10*k and 10*k-5 respectively.
    odds = m // 2
    even = _stride(m-odds, drift, phase//2, 0)
    odd = _stride(odds, drift, (phase+drift+5)//2, 1)
    return 100*(even+odd) + 25*odds


def _display_only(m, advance, initial):
    """Sum display squares after the reference stops, in squared tenths."""
    # Write the readings as c - 2*i plus a slowly changing integer.
    # The sum of squares on the progression uses its mean c-m+1.
    c, phase = divmod(initial, 10)
    score = m * (c-m+1)**2 + m*(m*m-1)//3
    speed = 20 - advance
    if speed < 0:
        speed, phase, sign = -speed, 9-phase, -1
    else:
        sign = 1

    # Each residual unit k first appears at start and changes all later
    # squares by 2*sign*(c-2*i)+2*k-1. At advances 18, 19, 23 and 24
    # the maximum tail lengths are 20, 10, 13 and 6, hence at most 4 jumps.
    jumps = (phase + speed*(m-1)) // 10
    for k in range(1, jumps+1):
        start = (10*k - phase + speed - 1) // speed
        score += (m-start) * (2*sign*(c-m+1-start) + 2*k-1)
    return score


def solve(n, a, b, d, expr, total):
    if n == 0:
        return 0
    bell = expr[0] == "+"
    square = expr[1] if bell else expr
    reference = square[1][2]
    pulse, duration = reference[4], -reference[5]
    advance = -a
    # The earliest possible bell window begins at index 42.
    if n <= 2:
        error = (b//d)*d - duration
        if n == 1:
            return error*error
        second = ((b+a)//d)*d - duration + pulse
        return error*error + second*second
    if n <= 42:
        return _together(n, pulse, pulse-advance, b-duration)

    # The duration is a multiple of both possible reference pulses.
    stop = duration // pulse
    end = (b-d)//advance + 1
    common = min(n, stop, end)
    score = _together(common, pulse, pulse-advance, b-duration)
    if n > common:
        if end < stop:
            # Only the reference is left. Its values are pulse times
            # consecutive descending integers down to one.
            top, bottom = stop-end, max(0, stop-n)
            score += pulse*pulse*(top*(top+1)*(2*top+1)
                                  - bottom*(bottom+1)*(2*bottom+1))//6
        elif stop < end:
            # Only the positive rounded display is left. Shift its origin.
            score += 100 * _display_only(min(n, end)-stop, advance, b+a*stop)

    if bell:
        contact = expr[2][7]
        radius = isqrt(-contact[5])*d
        width = radius // pulse
        # Intersect both half-open contact windows with the polling span.
        u, v = stop-width, stop+width+1
        p, q = (b-radius-d)//advance+1, (b+radius)//advance+1
        if v > n:
            u, v = min(u, n), n
        if q > n:
            p, q = min(p, n), n
        # For overlapping windows only the two unmatched ends count.
        mismatch = v-u + q-p if p >= v or u >= q else abs(u-p) + abs(v-q)
        score += contact[6] * mismatch
    return score
