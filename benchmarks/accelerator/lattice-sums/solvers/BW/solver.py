"""Compare two staircases using integer bounds at their endpoints.

For g = d*(p*x+q) - r*(a*x+b), the scaled gap d*r*(z-y) equals g
plus r times the left remainder minus d times the right remainder.
This gives two transition bands separated by a region of certain ties.
Each band needs only one sum on each line. Translate x to the start of
the band and fold the common charge into the left sum before calling it.
"""

from math import gcd

_ZERO = (0,)*10
_TAIL = (0,)*9
_LEVEL = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _reduce(line, n):
    a, b, d = line
    if d == 1:
        return line
    # The discarded part of b cannot carry across a multiple of d.
    g = gcd(a, d)
    if g > 1:
        a, b, d = line = a//g, b//g, d//g
    if d >= n:
        # A short schedule can follow a straight integer line throughout.
        u, t = divmod(a, d)
        v, s = divmod(b, d)
        if t*(n-1) + s < d:
            return u, v, 1
        if (d-t)*(n-1) <= s:
            return u+1, v, 1
    return line


def _shift(c, k):
    if c == _ZERO:
        return c
    a, b, h, e, f, j, p, q, r, s = c
    return (a+k*(b+k*(e+k*p)), b+k*(2*e+3*k*p), h+k*(f+k*q),
            e+3*k*p, f+2*k*q, j+k*r, p, q, r, s)


def _value(x, y, c):
    a, b, h, e, f, j, p, q, r, s = c
    return a+x*(b+x*(e+x*p)) + y*(h+x*(f+x*q)+y*(j+x*r+y*s))


def _tiny(start, count, left, right, pos, neg, hit, base):
    a, b, d = left
    p, q, r = right
    out = 0
    for x in range(start, start+count):
        y, z = (a*x+b)//d, (p*x+q)//r
        c = hit if (pos and y < z) or (neg and y > z) else base
        out += _value(x, y, c)
    return out


def _plain(start, count, line, c, cubic):
    if c == _ZERO:
        return 0
    a, b, d = line
    if count == 1:
        return _value(start, (a*start+b)//d, c)
    if start:
        c = _shift(c, start)
        b += a*start
    return cubic(count, a, b, d, c)


def _one_phase(n, left, positive, hit, base, cubic):
    # Reduced parallel lines one tick apart change the floor only at
    # remainder d-1 for a rise, or 0 for a fall. Locate that phase once.
    a, b, d = left
    start = ((-1 if positive else 0)-b)*pow(a, -1, d) % d
    out = _plain(0, n, left, base, cubic)
    if start >= n:
        return out
    y = (a*start+b)//d
    if start+d >= n:
        return out + _value(start, y, hit) - _value(start, y, base)
    # Along this progression x=start+d*i and the floor is exactly y+a*i.
    diff = tuple(h-k for h, k in zip(hit, base))
    k0, k1, k2, k3, k4, k5, k6, k7, k8, k9 = _shift(diff, start) if start else diff
    sq = d*d
    c = (k0, k1*d, k2, k3*sq, k4*d, k5, k6*sq*d, k7*sq, k8*d, k9)
    return out + cubic((n-1-start)//d+1, a, y, 1, c)


def _band(start, count, left, right, sign, hit, base, cubic, fourth):
    # Here z-y is either zero or sign. A primitive H with
    # H(x,y+sign) - H(x,y) = 12*(hit-base)(x,y) gives the answer
    # as (12*base - H)(x,y) + H(x,z), in units of one twelfth.
    if count <= 4:
        return _tiny(start, count, left, right, True, True, hit, base)
    a, b, d = left
    p, q, r = right
    if start:
        hit, base = _shift(hit, start), _shift(base, start)
        b, q = b + a*start, q + p*start
    if hit[1:] == _TAIL == base[1:]:
        changes = cubic(count, p, q, r, _LEVEL) - cubic(count, a, b, d, _LEVEL)
        return count*base[0] + sign*(hit[0]-base[0])*changes

    k0, k1, k2, k3, k4, k5, k6, k7, k8, k9 = base
    y, xy, yy = hit[2]-k2, hit[4]-k4, hit[5]-k5
    xxx, xxy, xyy, yyy = hit[6]-k6, hit[7]-k7, hit[8]-k8, hit[9]-k9
    # Sums of powers 0 through 3, valid at signed integer arguments.
    h2 = sign*(12*(hit[0]-k0)+2*yy) - 6*y
    h4 = sign*(12*(hit[1]-k1)+2*xyy) - 6*xy
    h5 = sign*(6*y+3*yyy) - 6*yy
    h7 = sign*12*(hit[3]-k3) - 6*xxy
    h8 = sign*6*xy - 6*xyy
    h9 = sign*4*yy - 6*yyy
    first = (12*k0, 12*k1, 12*k2-h2, 12*k3, 12*k4-h4, 12*k5-h5,
             12*k6, 12*k7-h7, 12*k8-h8, 12*k9-h9)
    second = (0, 0, h2, 0, h4, h5, 0, h7, h8, h9)
    if not (xxx or xxy or xyy or yyy):
        out = cubic(count, a, b, d, first) if first != _ZERO else 0
        return (out+cubic(count, p, q, r, second))//12
    u, v, w, t = 12*sign*xxx, 6*sign*xxy, 4*sign*xyy, 3*sign*yyy
    first += (0, -u, -v, -w, -t)
    second += (0, u, v, w, t)
    return (fourth(count, a, b, d, first, cubic)
            + fourth(count, p, q, r, second, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    # Express the comparison as a union of strict directions. The
    # equality charge is always 'no' after this exchange.
    if rel in ("==", "<=", ">="):
        yes, no = no, yes
    if left == right or yes == no:
        return _plain(0, n, left, no, cubic)
    pos = rel not in (">", "<=")
    neg = rel not in ("<", ">=")
    if n <= 4:
        return _tiny(0, n, left, right, pos, neg, yes, no)

    left = _reduce(left, n)
    right = _reduce(right, n)
    a, b, d = left
    p, q, r = right
    slope = p*d-a*r
    low = q*d-b*r
    high = low + (n-1)*slope
    reverse = slope < 0
    if reverse:
        low, high, slope = high, low, -slope

    # The remainder bounds imply z>y needs g >= r, and z<y needs
    # g <= -d. Beyond the outer thresholds the strict order is certain.
    pos = pos and high >= r
    neg = neg and low <= -d
    if not (pos or neg):
        return _plain(0, n, left, no, cubic)
    scale = d*r
    if low > scale-d or high < r-scale:
        return _plain(0, n, left, yes, cubic)
    if d > 1 and r > 1:
        if not slope:
            # Equal reduced slopes have the same denominator. A shift
            # of d-1 exchanges the common and exceptional outcomes.
            width = abs(q-b)
            if width == 1:
                return _one_phase(n, left, pos, yes, no, cubic)
            if width == d-1:
                return _one_phase(n, left, neg, no, yes, cubic)
        if low >= 0 and high <= scale:
            return _band(0, n, left, right, 1, yes, no, cubic, fourth)
        if high <= 0 and low >= -scale:
            return _band(0, n, left, right, -1, yes, no, cubic, fourth)

    # Walk in increasing g. Each stop is the first excluded gap.
    # Tuple entries are certain charges and integers denote band signs.
    out = prev = 0
    if pos and neg:
        # A single step can skip the entire interval of possible ties.
        if slope > 2*scale-d-r and (r-scale-1-low)//slope == (scale-d-low)//slope:
            return _plain(0, n, left, yes, cubic)
        if low < r-scale and high > scale-d and yes != _ZERO:
            # Charge the two outer tails together, correcting only ties.
            out = _plain(0, n, left, yes, cubic)
            no, yes = tuple(b-a for a, b in zip(yes, no)), _ZERO
        pieces = ((r-scale, yes), (1-d, -1), (r, no),
                  (scale-d+1, 1), (high+1, yes))
    elif pos:
        pieces = ((r, no), (scale-d+1, 1), (high+1, yes))
    else:
        pieces = ((r-scale, yes), (1-d, -1), (high+1, no))
    for edge, mode in pieces:
        if edge <= low:
            continue
        end = n if edge > high else (edge-low-1)//slope+1
        if end == prev:
            continue
        start = n-end if reverse else prev
        if type(mode) is int:
            out += _band(start, end-prev, left, right, mode, yes, no, cubic, fourth)
        else:
            out += _plain(start, end-prev, left, mode, cubic)
        if end == n:
            break
        prev = end
    return out
