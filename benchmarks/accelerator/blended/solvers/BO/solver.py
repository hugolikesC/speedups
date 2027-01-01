"""Sweep changes in a polynomial, charging each jump to a single prefix.

Use a power-of-two radix B to represent a polynomial by its value at
x=B**3, y=B**4. Degrees up to three occupy distinct places, with no
division needed during construction. A bound from the actual tree keeps
the words short and permits exact signed decoding even after subtraction.
Every branch introduces at most four switches along a monotone coordinate.
Child expressions are visited only on disjoint active intervals. With k
branches, at most 4*k+1 runs can reach the final sweep.
"""

from math import isqrt
from operator import add, sub, mul, ge, gt, le, lt, eq, ne


_OPS = {"+": add, "-": sub, "*": mul}
_TEST = {">=": ge, ">": gt, "<=": le, "<": lt, "==": eq, "!=": ne}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    if e[0] == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    return _OPS[e[0]](_point(e[1], x, y), _point(e[2], x, y))


def _bound(e, y):
    # Upper bound on the sum of absolute coefficients on every piece.
    if type(e) is tuple:
        left = _bound(e[-2], y)
        right = _bound(e[-1], y)
        return left*right if e[0] == "*" else left+right
    if type(e) is int:
        return abs(e)
    return 1 if e == "x" else y


def _switches(e, descending):
    """Return ordered integer cuts and the two alternating expressions."""
    _, _, rel, u, v, w, yes, no = e
    if descending:
        v = -v  # Use -y as the increasing coordinate.
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if not (u or v):
        return (), yes if _TEST[rel](w, 0) else no, None
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equal = rel in ("==", "!=")
    strict = rel in ("<", ">=")
    if not u:
        if equal:
            t, rem = divmod(-w, v)
            return (() if rem else (t, t+1)), no, yes
        return ((-w-strict)//v + 1,), yes, no

    # For positive u, test the square of 2*u*t+v against the discriminant.
    disc = v*v - 4*u*w - strict
    if disc < 0:
        return (), no, yes
    r = isqrt(disc)
    scale = 2*u
    if not equal:
        return (-((v+r)//scale), (r-v)//scale+1), no, yes
    cuts = []
    if r*r == disc:
        for root in ((-v-r, -v+r) if r else (-v,)):
            t, rem = divmod(root, scale)
            if not rem:
                cuts.extend((t, t+1))
    return cuts, no, yes


def _combine(op, left, right, hi):
    # Unchanging operands stay plain integers. Otherwise merge runs by end.
    if type(left) is int:
        return [(stop, op(left, p)) for stop, p in right]
    if type(right) is int:
        return [(stop, op(p, right)) for stop, p in left]
    out = []
    i = j = 0
    end1, p = left[0]
    end2, q = right[0]
    while True:
        stop = end1 if end1 < end2 else end2
        out.append((stop, op(p, q)))
        if stop == hi:
            return out
        if stop == end1:
            i += 1
            end1, p = left[i]
        if stop == end2:
            j += 1
            end2, q = right[j]


def _runs(e, lo, hi, ctx):
    if type(e) is int:
        return e
    if type(e) is str:
        return ctx[0] if e == "x" else ctx[1]
    if e[0] != "if":
        left = _runs(e[1], lo, hi, ctx)
        right = _runs(e[2], lo, hi, ctx)
        op = _OPS[e[0]]
        if type(left) is int and type(right) is int:
            return op(left, right)
        return _combine(op, left, right, hi)

    rounded = e[1] == "y"
    _, y, step, bias, d, descending = ctx
    if rounded and not step:
        _, _, rel, u, v, w, yes, no = e
        return _runs(yes if _TEST[rel]((u*y+v)*y+w, 0) else no, lo, hi, ctx)

    cuts, current, other = _switches(e, rounded and descending)
    pieces = []
    for t in cuts:
        # First x where the increasing coordinate is at least t. Skipped
        # levels can map several switches to the very same position.
        stop = (d*t + bias)//step if rounded else t
        if stop >= hi:
            break
        if stop > lo:
            part = _runs(current, lo, stop, ctx)
            if type(part) is int:
                pieces.append((stop, part))
            else:
                pieces.extend(part)
            lo = stop
        current, other = other, current
    last = _runs(current, lo, hi, ctx)
    if not pieces:
        return last
    if type(last) is int:
        pieces.append((hi, last))
    else:
        pieces.extend(last)
    return pieces


def solve(n, a, b, d, expr, total):
    if n == 0:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        if expr == "x":
            return n*(n-1)//2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n <= 3:
        return sum(_point(expr, x, (a*x+b)//d) for x in range(n))

    # If the endpoint floors interpolate with an integer slope, the whole
    # line does too. Its fractional error stays in [0,1) by linearity.
    y0 = b//d
    slope, rem = divmod((a*(n-1)+b)//d - y0, n-1)
    bound = _bound(expr, 1 if rem else abs(y0)+abs(slope))
    if not bound:
        return 0
    # A coefficient jump is at most twice the bound. Two extra bits keep
    # even its signed magnitude strictly below half a radix unit.
    width = bound.bit_length() + 2
    half = 1 << (width-1)
    mask = 2*half-1
    xcode = 1 << (3*width)
    ycode = 1 << (4*width) if rem else y0 + slope*xcode
    step = abs(a) if rem or slope else 0
    # For decreasing y, -y = floor((-a*x + d-1-b)/d). The inverse
    # threshold map rounds up in either increasing coordinate.
    bias = a-1-b if a > 0 else b-a-d
    runs = _runs(expr, 0, n, (xcode, ycode, step, bias, d, a < 0))
    if type(runs) is int:
        if -half < runs < half:
            return n*runs
        runs = [(n, runs)]

    # Each run adds its polynomial on the prefix to its right endpoint
    # and subtracts it up to its left endpoint. Combine the two at each cut.
    answer = after = 0
    for i in range(len(runs)-1, -1, -1):
        stop, p = runs[i]
        jump = p - after
        if not jump:
            continue
        # An isolated point can be corrected directly against the polynomial
        # to its right, leaving that polynomial in effect for the next cut.
        point = i and runs[i-1][0] == stop-1
        if not point:
            after = p
        if -half < jump < half:
            answer += jump if point else stop*jump
            continue
        # Drop each signed digit by biasing it before an arithmetic shift.
        # Occupied positions are 0, 3, 4, 6 through 12.
        z = jump + half
        c0 = (z & mask) - half
        z = (z >> (3*width)) + half
        cx = (z & mask) - half
        z = (z >> width) + half
        cy = (z & mask) - half
        z >>= 2*width
        if not z:
            if point:
                x = stop-1
                answer += c0 + cx*x + cy*((a*x+b)//d)
            elif not cy:
                answer += c0*stop + cx*stop*(stop-1)//2
            else:
                answer += total(stop, a, b, d, (c0, cx, cy, 0, 0, 0, 0, 0, 0, 0))
            continue
        c = [c0, cx, cy, 0, 0, 0, 0, 0, 0, 0]
        j = 3
        while z:
            z += half
            c[j] = (z & mask) - half
            z >>= width
            j += 1
        if point:
            x = stop-1
            y = (a*x+b)//d
            answer += (c0 + x*(cx+x*(c[3]+x*c[6]))
                       + y*(cy+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))
        else:
            answer += total(stop, a, b, d, tuple(c))
    return answer
