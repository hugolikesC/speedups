"""Sum a branch expression by processing changes in its polynomial.

An interval has a single signed integer encoding all its coefficients.
Addition and multiplication of these encodings use Python integer arithmetic.
At an interval boundary only the coefficient change needs a prefix sum.
Both inputs are monotone, so each quadratic test supplies at most four
boundaries regardless of the length of the schedule.
"""

from math import isqrt
from operator import add, sub, mul, eq, ne, gt, ge, lt, le

_OP = {"+": add, "-": sub, "*": mul}
_TEST = {"==": eq, "!=": ne, ">": gt, ">=": ge, "<": lt, "<=": le}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _point(node, x, y):
    if type(node) is not tuple:
        return x if node == "x" else y if node == "y" else node
    op = node[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    return _OP[op](_point(node[1], x, y), _point(node[2], x, y))


def _bound(node):
    # Bound the sum of absolute coefficients along any path. Products of
    # these bounds also cover contributions landing in the same slot.
    if type(node) is not tuple:
        return abs(node) if type(node) is int else 1
    left = _bound(node[-2])
    right = _bound(node[-1])
    if node[0] == "*":
        return left * right
    return max(left, right) if node[0] == "if" else left + right


def _switches(rel, u, v, w):
    """Initial truth at negative infinity and sorted integer toggle points."""
    if not u and not v:
        return _TEST[rel](w, 0), ()
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if rel == "==" or rel == "!=":
        outside = rel == "!="
        if not u:
            t, r = divmod(-w, v)
            return outside, () if r else (t, t+1)
        disc = v*v - 4*u*w
        if disc < 0 or (s := isqrt(disc))**2 != disc:
            return outside, ()
        cuts = []
        for top in ((-v-s, -v+s) if s else (-v,)):
            t, r = divmod(top, 2*u)
            if not r:
                cuts.extend((t, t+1))
        return outside, cuts

    # Reduce strict tests and their complements to integer P(t) <= 0.
    w += rel == "<" or rel == ">="
    lower = rel[0] == "<"
    if not u:
        return lower, ((-w)//v + 1,)
    disc = v*v - 4*u*w
    if disc < 0:
        return not lower, ()
    # (2*u*t + v)**2 <= disc. Equal cuts cancel for an empty interval.
    s = isqrt(disc)
    return not lower, (-((v+s)//(2*u)), (s-v)//(2*u) + 1)


def _join(op, left, right):
    # Two changing children advance together without a Cartesian product.
    if type(left) is int:
        return [(stop, op(left, p)) for stop, p in right]
    if type(right) is int:
        return [(stop, op(p, right)) for stop, p in left]
    out = []
    i = j = 0
    while i < len(left):
        l, p = left[i]
        r, q = right[j]
        out.append((min(l, r), op(p, q)))
        i += l <= r
        j += r <= l
    return out


def _pieces(node, lo, hi, env):
    if type(node) is not tuple:
        return env[0] if node == "x" else env[1] if node == "y" else node
    op = node[0]
    if op != "if":
        left = _pieces(node[1], lo, hi, env)
        right = _pieces(node[2], lo, hi, env)
        if type(left) is int and type(right) is int:
            return _OP[op](left, right)
        return _join(_OP[op], left, right)

    _, var, rel, u, v, w, yes, no = node
    if var == "y":
        _, _, a, b, d = env
        if not a:
            t = b // d
            chosen = yes if _TEST[rel]((u*t + v)*t + w, 0) else no
            return _pieces(chosen, lo, hi, env)
        if a < 0:
            # Switch to the increasing quantity -y for this test only.
            a, b, v = -a, d-1-b, -v
    active, cuts = _switches(rel, u, v, w)
    if not active:
        yes, no = no, yes
    result = []
    for t in cuts:
        cut = t if var == "x" else (t*d - b + a - 1)//a
        if cut >= hi:
            break
        if cut > lo:
            part = _pieces(yes, lo, cut, env)
            if type(part) is int:
                result.append((cut, part))
            else:
                result.extend(part)
            lo = cut
        # Toggle even when y skips a level or two cuts coincide.
        yes, no = no, yes
    part = _pieces(yes, lo, hi, env)
    if not result:
        return part
    if type(part) is int:
        result.append((hi, part))
    else:
        result.extend(part)
    return result


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is not tuple:
        if expr == "x":
            return n * (n-1) // 2
        if expr == "y":
            if not a or n == 1:
                return n * (b//d)
            return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
        return n * expr
    if n <= 2:
        value = _point(expr, 0, b//d)
        return value if n == 1 else value + _point(expr, 1, (a+b)//d)

    # In base B, x**i * y**j lands at digit i+4*j, unique up to degree 3.
    # B exceeds four times the coefficient bound. Even a signed difference
    # of two adjacent coefficients is strictly between -B/2 and B/2.
    norm = _bound(expr)
    if not norm:
        return 0
    width = norm.bit_length() + 2
    base = 1 << width
    block = 4 * width
    pieces = _pieces(expr, 0, n, (base, 1 << block, a, b, d))
    if type(pieces) is int:
        if pieces.bit_length() < width:
            return n * pieces
        pieces = ((n, pieces),)

    half, mask = base >> 1, base - 1
    twice = 2 * width
    pair = half + (half << width)
    bias = pair + (pair << twice)
    step = abs(a)
    answer = following = 0
    for i in range(len(pieces)-1, -1, -1):
        # Adjacent prefix differences telescope. Any shared higher terms
        # cancel before invoking the rounded summation routine.
        end, poly = pieces[i]
        change = poly - following
        if not change:
            continue
        bits = change.bit_length()
        if bits < twice:
            if bits < width:
                answer += end * change
            else:
                z = change + half
                answer += end*((z & mask) - half) + (z >> width)*end*(end-1)//2
            following = poly
            continue

        # Add half a radix to each digit in one four-digit block. This
        # makes every low digit unsigned before shifting out the next block.
        z = change + bias
        c0 = (z & mask) - half
        cx = ((z >> width) & mask) - half
        xx = ((z >> twice) & mask) - half
        xxx = ((z >> (3*width)) & mask) - half
        z >>= block
        if z:
            if z.bit_length() < width:
                cy = z
                xy = xxy = yy = xyy = yyy = 0
            else:
                z += bias
                cy = (z & mask) - half
                xy = ((z >> width) & mask) - half
                xxy = ((z >> twice) & mask) - half
                z = (z >> block) + bias
                yy = (z & mask) - half
                xyy = ((z >> width) & mask) - half
                yyy = z >> block

            # The unprocessed prefix already includes 'following'. For a
            # single point or a plateau, correct just this span, leaving
            # that prefix unchanged for the next iteration.
            start = pieces[i-1][0] if i else 0
            if (end-1-start)*step >= d or (y := (a*start+b)//d) != (a*(end-1)+b)//d:
                weights = (c0, cx, cy, xx, xy, yy, xxx, xxy, xyy, yyy)
                answer += total(end, a, b, d, weights)
                following = poly
                continue
            c0 += y * (cy + y*(yy + y*yyy))
            cx += y * (xy + y*xyy)
            xx += y * xxy
        else:
            start = 0
            following = poly
        hi = end * (end-1) // 2
        lo = start * (start-1) // 2
        answer += (end-start)*c0 + (hi-lo)*cx
        if xx:
            answer += xx * (hi*(2*end-1) - lo*(2*start-1)) // 3
        if xxx:
            answer += xxx * (hi-lo) * (hi+lo)
    return answer
