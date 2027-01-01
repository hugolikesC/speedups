"""Count agreement by signed timing error for the two target clocks.

Write T for tick milliseconds, I for the odd frame interval and S for
subdivisions per millisecond. Remove the common nominal travel I*x.
The remaining readings in subdivisions are L=b+g*x and R=q-h*x.
Both clocks assign error e = T*y-I*x exactly when

    S*e <= L,R < S*(e+T)     and     x = -inverse(I)*e  (mod T).

One residual rises, the other falls. At their crossing the smaller
one reaches its maximum and the larger one its minimum. Thus every
possible error lies in [top-T+1,top], where top is the crossing value
floored to milliseconds. For each error the two inequalities give one
time interval, and a difference of floors counts its congruent frames.

The sensor has at most 32 error values. Compute all the bounds together
in one integer per bound, one 32-bit field per error, without traversing
either clock's period. The final product extracts a weighted sum.
"""


def _bounds(first, step, divisor, period, need_exit, ones, indices):
    """Pack floors for an affine numerator and a copy increased by period."""
    slope, r = divmod(step, divisor)
    base = slope * indices
    residual = r * indices
    # Each remainder numerator u is in [0,32*divisor). Rounding up
    # 2**27/divisor costs less than 1/divisor after multiplication
    # since 32*1504**2 < 2**27. Thus the integer part is exact and
    # below 32, so each product fits one field before the shift.
    mult = ((1 << 27)-1)//divisor + 1
    mask = 31 * ones
    v, r = divmod(first, divisor)
    enter = base + v*ones + (((residual + r*ones)*mult >> 27) & mask)
    if not need_exit:
        return enter, 0
    v, r = divmod(first + period, divisor)
    leave = base + v*ones + (((residual + r*ones)*mult >> 27) & mask)
    return enter, leave


def _splice(low, middle, high, i, j):
    """Take fields below i, in [i,j), and from j onwards, respectively."""
    a = (1 << (32*i))-1
    b = (1 << (32*j))-1
    return (low & a) | (middle & (a ^ b)) | (high & ~b)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, period = left
    p, q, _ = right
    tick, interval = period >> 20, a >> 20
    missed = no[0]
    if n <= 2:
        y = b//period
        score = yes[5]*y*y if y == q//period else missed
        if n == 1:
            return score
        y = (a+b)//period
        return score + ((tick*y-interval)**2 if y == (p+q)//period else missed)

    scale = 1 << 20
    g, h = a - interval*scale, interval*scale - p
    gap = q-b
    stop = n-1
    short = stop*(g if g > h else h) < scale//2
    if short:
        # Neither clock has used up its initial half-millisecond margin.
        # Each allowed error occurs once in every T consecutive frames.
        top = b >> 20
        width = tick - (gap >> 20)
        start = top-width+1
        if n % tick == 0:
            squares = width*(top*top - top*(width-1))
            squares += width*(width-1)*(2*width-1)//6
            return (n//tick)*(squares + (tick-width)*missed)
    else:
        # Past this cutoff the clocks differ by at least one tick.
        # Before crossing, the allowable errors expand from [first,last]
        # to the final frame's interval. After crossing they shrink.
        stop = min(stop, (gap+period)//(g+h))
        first, last = (q >> 20) - tick + 1, b >> 20
        past = stop*(g+h) > gap
        L, R = (b+g*stop) >> 20, (q-h*stop) >> 20
        if past:
            top = (b + g*gap//(g+h)) >> 20
            start = top - tick + 1
        else:
            start, top = R-tick+1, L
        width = top-start+1

    # Pack 1, j, j**2 for j=0..width-1 by the finite geometric sum
    # and its first two differences after multiplying by 2**32-1.
    radix = (1 << 32)-1
    end = 1 << (32*width)
    ones = (end-1)//radix
    indices = ((width-1)*end - ones + 1)//radix
    squares = ((width-1)**2*end - 2*indices + ones - 1)//radix
    # An odd interval has eighth power 1 modulo 32, hence also modulo 16.
    inv = interval**7 & (tick-1)
    shift = tick.bit_length()-1
    # A bound u contributes floor((u+inv*e)/T). Add S before division
    # to make every field nonnegative. The common bias S/T cancels.
    # T < g,h <= 47 and |e| < 48 keep all quotients below 2**19.
    # The common offset exceeds T*S/min(g,h) + 31*48, so even the
    # earliest possible bound plus inv*e is nonnegative after bias.
    mask = ((1 << 19)-1)*ones
    bias = scale + inv*start
    origin = (bias-1)*ones + inv*indices
    lower = (origin >> shift) & mask
    upper = ((origin+(stop+1)*ones) >> shift) & mask
    if not short:
        # Last excluded frame before entering the left interval is
        # floor((S*e-b-1)/g), and for the right it is floor((q-S*(e+T))/h).
        # Adding TS to each numerator gives the last included frame.
        # Fold inv*e and the bias into each numerator before dividing.
        l0, l1 = _bounds(scale*start-b-1 + g*bias, scale+g*inv,
                         g*tick, period, past, ones, indices)
        r0, r1 = _bounds(q-scale*(start+tick) + h*bias, h*inv-scale,
                         h*tick, period, past, ones, indices)
        # Low errors enter as the right clock falls, high ones as the
        # left clock rises. After crossing they leave by the opposite
        # clocks. The final overlap [L-T+1,R] can be empty.
        lower = _splice(r0, lower, l0, first-start, last-start+1)
        if past:
            upper = _splice(l1, upper, r1, L-tick+1-start, R-start+1)
    # Every included real interval contains the earlier of the crossing
    # and stop. Rounding can leave zero frames, never a negative count.
    counts = upper - lower

    # Credit missed-e**2 for each agreement, reversing the weights for
    # convolution. The initial gap is at most 5*T/16 ms and g+h > 2*T,
    # so only the first 21*S/32 frames can agree. This bound is a
    # multiple of T. Each error occurs at most (21*S/32)/T times, and
    # |e| < 2*T makes all credits nonnegative. Even T products sum
    # to at most (21*S/32)*4096 < 2**32, so no fields can carry.
    credit = (missed-top*top)*ones + 2*top*indices - squares
    saved = ((counts*credit) >> (32*(width-1))) & radix
    return n*missed - saved
