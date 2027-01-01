"""Sum squared saw errors using modular offsets and changes of mark.

Reverse each prefix to visit offsets by positive steps. The end mark can
be used throughout, since changing a target alters a squared error by an
affine function of the offset. Only the visible run (at most nine cuts)
needs separate weights. No rounded polynomial callback is required.
"""

from math import gcd, isqrt


def _moment(n, h, start, d, c=None):
    """Sum L = 2*r-d or Q = 6*r*(r-d) + d*d + c*L over step-h residues.

    Both have a primitive symmetric in h and d. For L use F(z)=z*(z-h-d).
    For Q use F(z)=z*(2*z*z+(c-3*s)*z+s*(s-c)+h*d), s=h+d.
    F(r+h)-F(r) is h times the desired term. At a wrap, F(r+d)-F(r)
    contributes d times the same form with modulus h. The wrapped starts
    read backwards form a progression from end % h with step d % h.
    """
    original = d
    carry = 0
    while h and n > 1:
        wraps, end = divmod(start + n*h, d)
        if end == start:
            break
        # Factor F(end)-F(start) before evaluating it.
        pair = end + start
        factor = pair - d - h
        if c is not None:
            factor = factor * (pair + factor + c) + h*d - 2*start*end
        # The original sum equals (carry + original * current sum) / d.
        # Substituting the wrap identity makes this division exact.
        carry = (carry*h + original*(end-start)*factor) // d
        if not wraps:
            return carry // h
        n, start, d, h = wraps, end % h, h, d % h
    # On complete cycles the residues are start % g + j*g in some
    # order. Averaging either moment replaces its modulus by g.
    if h and n > 1:
        g = gcd(d, h)
        start %= g
    else:
        g = d
    value = 2*start - g
    if c is not None:
        value = 6*start*(start-g) + g*g + c*value
    return (carry + original*n*value) // d


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    weights, marks = expr[1], expr[2][1][2]
    h = -a
    centred = marks[2] == "<="
    inset = marks[7][7] if centred else marks[7]

    # The visible interval starts no earlier than cut two. Even the
    # widest central band starts after the first two positions.
    if n <= 2:
        error = b % d - inset
        if n == 1:
            return error*error
        second = (b-h) % d - inset
        return error*error + second*second

    half = d // 2
    if centred:
        band = isqrt(-marks[5])
        # First central cut, then first cut strictly below the band.
        enter = (b - (band+1)*d) // h + 1
        leave = (b + band*d) // h + 1
    else:
        enter = leave = b // h + 1

    centre = -weights[4] // 2
    radius = isqrt(centre*centre - weights[5])
    lo, hi = centre-radius, min(n, centre+radius+1)
    # The visible window ends by cut 19, before the negative half.
    if n <= 9:
        score = 0
        for i in range(n):
            error = (b-h*i) % d - (inset if i < enter else half)
            score += error*error * (weights[6] if lo <= i < hi else 1)
        return score

    bonus = 0
    for i in range(lo, hi):
        error = (b-h*i) % d - (inset if i < enter else half)
        bonus += error*error
    score = bonus * (weights[6]-1)

    target = inset
    if n > enter:
        # Relative to a centred mark, the two mirrored squared errors
        # differ by gap**2 + gap*L and gap**2 - gap*L respectively.
        gap = half - inset
        early = _moment(enter, h, (b-h*(enter-1)) % d, d)
        if n <= leave:
            target = half
            score += gap * (early + gap*enter)
        else:
            target = d-inset
            if enter == leave:
                score += 2*gap*early
            else:
                middle = _moment(leave, h, (b-h*(leave-1)) % d, d)
                score += gap * (early + middle - gap*(leave-enter))

    # Six times the squared miss is Q plus a constant for this target.
    moment = _moment(n, h, (b-h*(n-1)) % d, d, 3*(d-2*target))
    return score + (moment + n*(2*d*d-6*target*(d-target))) // 6
