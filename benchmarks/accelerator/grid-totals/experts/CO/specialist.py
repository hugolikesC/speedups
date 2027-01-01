"""Total proof pixels for six postcard strips, in their artwork order.

Both chains of bounds have known slope order. Five cards have integral
slopes or quarter slopes. Group the latter into four columns with a
common height. Only the two edges of the scanned card may need a general
floor sum, and even they often have an integral slope on a short piece.
"""


def _chain(lines, width):
    """Minimum of (a*x+b)/d in decreasing slope order at integer columns."""
    stack = []
    for u, v, b in lines:
        a, d = -u, abs(v)
        while stack:
            first, p, q, r = stack[-1]
            cut = -((q*d-b*r)//(p*d-a*r))
            if cut > first:
                if cut < width:
                    stack.append((cut, a, b, d))
                break
            stack.pop()
        else:
            stack.append((0, a, b, d))
    return stack


def _ramp(n, m, t, a, d, h, k4):
    """Sum 240 times the column primitive on an arithmetic progression.

    For X=x+w and K=w*(1-w), summing the proof cost over 0 <= y < T
    gives F = X*T*(T²-1) + 3*h*T*(X²+X*T+K).
    X and T have endpoint sums m and t and strides d and a. Expand about
    their means. Odd powers of the centred index vanish, and the second
    and fourth moments are z/12 and z*(3*z-4)/240 for z=n²-1.
    """
    z = n*n - 1
    p, q = a*a, a*d
    centre = 15*t*(m*(t*t-4) + 6*h*(m*(m+t)+k4))
    spread = (15*t*(p*m+q*t) + 30*h*((p+2*q)*m+(d*d+2*q)*t)
              + q*(p*(3*z-4)-20))
    return n*(centre + z*spread)


def _flat(n, m, t, h, k4):
    """Same sum at constant T=t over n consecutive columns."""
    return 60*n*t*(2*m*(t*t-1) + h*(3*m*(m+2*t)+n*n-1+3*k4))


def _piece(n, x, a, b, d, h, k, fourth):
    # x here is the initial X. T(i) = floor((a*i+b)/d).
    m = 2*x+n-1
    if not a or n == 1:
        return _flat(n, m, b//d, h, 4*k)
    if d == 1:
        return _ramp(n, m, 2*b+a*(n-1), a, 1, h, 4*k)
    if d == 4:
        # Extend both ends to complete plateaux, then deduct the padding.
        # Within each group X has variance 5/4. Only X² needs a correction.
        first, offset = divmod(b, 4)
        if a < 0:
            offset = 3-offset
        groups = (n+offset+3)//4
        if groups == 1:
            return _flat(n, m, first, h, 4*k)
        extra = 4*groups - offset - n
        last = first + a*(groups-1)
        if groups == 2:
            split = 4 - offset
            return (_flat(split, 2*x+split-1, first, h, 4*k)
                    + _flat(n-split, m+split, last, h, 4*k))
        total = 4*_ramp(groups, m+extra-offset, first+last, a, 4, h, 4*k+5)
        if offset:
            total -= _flat(offset, 2*x-offset-1, first, h, 4*k)
        if extra:
            total -= _flat(extra, 2*(x+n)+extra-1, last, h, 4*k)
        return total

    # The scanned diagonal has slope near -1. T(i)+i is monotone,
    # so equal endpoint values certify a straight run over the piece.
    drift = a+d
    start, stop = b//d, (b+drift*(n-1))//d
    if stop == start:
        return _ramp(n, m, 2*start-n+1, -1, 1, h, 4*k)
    if abs(stop-start) == 1:
        # Split on the first column carrying the new integer intercept.
        if drift > 0:
            cut = -((b-stop*d)//drift)
        else:
            cut = (b-start*d)//-drift + 1
        return (_ramp(cut, 2*x+cut-1, 2*start-cut+1, -1, 1, h, 4*k)
                + _ramp(n-cut, m+cut, 2*stop-cut-n+1, -1, 1, h, 4*k))
    r = 3*h
    weights = (0, 0, r*(x*x+k)-x, 0, 2*r*x-1, r*x, 0, r, r, x,
               0, 0, 0, 1, 0)
    return 240*fourth(n, a, b, d, weights)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    w, h = c[5]//3, c[3]//3
    k = w*(1-w)
    # The saved pixel centre satisfies every strip, even when travel on
    # one axis vanishes. For a single row or column use a cubic prefix.
    if width == 1 or height == 1:
        lo, hi = 0, max(width, height)-1
        for u, v, cap in rules:
            slope = v if width == 1 else u
            if slope > 0:
                hi = min(hi, cap//slope)
            else:
                lo = max(lo, -(cap//-slope))
        hi += 1
        if width == 1:
            return w*(hi*((hi+3*h)*hi+3*h-1) - lo*((lo+3*h)*lo+3*h-1))
        return h*(hi*(hi+1)*(hi+3*w-1) - lo*(lo+1)*(lo+3*w-1))

    # Odd numbered rules bound -y, even ones y. Insert the grid bounds
    # between the shallow slopes. The scan's tilt always lies between
    # one quarter and four, so neither sort nor parallel tests are needed.
    top = _chain((rules[10], rules[8], rules[6], (0, 1, height-1),
                  rules[4], rules[2], rules[0]), width)
    bottom = _chain((rules[1], rules[3], rules[5], (0, -1, 0),
                     rules[7], rules[9], rules[11]), width)

    # The sum of these envelopes must be nonnegative. It is concave and
    # contains the design centre in its feasible interval. Jump from each
    # outside endpoint to the zero of its active pair until it fits.
    left, right = 0, width-1
    i = j = 0
    while True:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        if (a*left+b)*r + (p*left+q)*d >= 0:
            break
        left = -((b*r+q*d)//(a*r+p*d))
        while i+1 < len(top) and top[i+1][0] <= left:
            i += 1
        while j+1 < len(bottom) and bottom[j+1][0] <= left:
            j += 1
    i, j = len(top)-1, len(bottom)-1
    while True:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        if (a*right+b)*r + (p*right+q)*d >= 0:
            break
        right = (b*r+q*d)//(-a*r-p*d)
        while top[i][0] > right:
            i -= 1
        while bottom[j][0] > right:
            j -= 1

    # The upper exclusive height is 1+floor(top), the lower height is
    # -floor(bottom). On empty columns within the projection they coincide.
    total = 0
    for sign, chain in ((1, top), (-1, bottom)):
        end = right+1
        for start, a, b, d in reversed(chain):
            if start >= end:
                continue
            if start < left:
                start = left
            if sign > 0:
                b += d
            else:
                a, b = -a, d-1-b
            total += sign*_piece(end-start, start+w, a, b+a*start, d, h, k, fourth)
            if start == left:
                break
            end = start
    return total//240
