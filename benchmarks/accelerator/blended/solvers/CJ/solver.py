"""Exact branch intervals, packed cubics and one prefix per change.

A run ending at j contributes its polynomial P to the prefix of length j
and subtracts it from the prefix at its start. Combine neighbors first.
Shared terms vanish before the floor sum at each joint. An isolated
point can be charged as a direct correction to the previous run.
For an isolated run involving y, translate x to its left endpoint so
that only one nontrivial callback is needed. Each test can add at most
four boundaries, no matter how large the summation interval is.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, gt, ge, eq, ne


_OP = {"+": add, "-": sub, "*": mul}
_TEST = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}

# Kronecker substitution. Degree <= 3 makes i+4j unique for x^i y^j.
# At most 40 leaves of norm <= 10000 give a 10000**40 budget, since
# products and sums both fit the product of the two subtree budgets.
# Folding an affine y increases it by at most (2*10**11)**3, one factor
# per degree. Twice even this bound fits a signed digit at a joint.
_W = 660
_X = 1 << _W
_Y = 1 << (4*_W)
_MASK = _X - 1
_HALF = _X >> 1
_XBIAS = _HALF | (_HALF << _W)
_XBIAS |= _XBIAS << (2*_W)
_BIAS = _XBIAS | (_XBIAS << (4*_W)) | (_XBIAS << (8*_W)) | (_HALF << (12*_W))


def _coeffs(p):
    # Offset each signed digit simultaneously, avoiding a carry chain.
    p += _BIAS
    return ((p & _MASK) - _HALF,
            ((p >> _W) & _MASK) - _HALF,
            ((p >> (4*_W)) & _MASK) - _HALF,
            ((p >> (2*_W)) & _MASK) - _HALF,
            ((p >> (5*_W)) & _MASK) - _HALF,
            ((p >> (8*_W)) & _MASK) - _HALF,
            ((p >> (3*_W)) & _MASK) - _HALF,
            ((p >> (6*_W)) & _MASK) - _HALF,
            ((p >> (9*_W)) & _MASK) - _HALF,
            ((p >> (12*_W)) & _MASK) - _HALF)


def _prefix(n, p, a, b, d, total):
    bits = p.bit_length()
    if bits < _W:
        return n*p
    if bits < 4*_W:
        p += _XBIAS
        t = n*(n-1)//2
        s = n*((p & _MASK)-_HALF) + t*(((p >> _W) & _MASK)-_HALF)
        if bits < 2*_W:
            return s
        q = ((p >> (2*_W)) & _MASK)-_HALF
        r = (p >> (3*_W))-_HALF
        return s + t*(2*n-1)*q//3 + t*t*r
    return total(n, a, b, d, _coeffs(p))


def _correction(x, end, p, a, b, d, total):
    if p.bit_length() < _W:
        return p*(end-x)
    b += a*x
    c, X, Y, XX, XY, YY, XXX, XXY, XYY, YYY = _coeffs(p)
    c += x*(X + x*(XX + x*XXX))
    Y += x*(XY + x*XXY)
    YY += x*XYY
    if end == x+1:
        y = b//d
        return c + y*(Y + y*(YY + y*YYY))
    shifted = (c, X+x*(2*XX+3*x*XXX), Y, XX+3*x*XXX, XY+2*x*XXY,
               YY, XXX, XXY, XYY, YYY)
    return total(end-x, a, b, d, shifted)


def _merge(left, right, fn):
    if type(left) is int:
        return [(end, fn(left, q)) for end, q in right]
    if type(right) is int:
        return [(end, fn(p, right)) for end, p in left]
    result = []
    i = j = 0
    while i < len(left):
        l, p = left[i]
        r, q = right[j]
        result.append((l if l < r else r, fn(p, q)))
        if l <= r:
            i += 1
        if r <= l:
            j += 1
    return result


def _append(runs, node, lo, hi, env):
    part = _compile(node, lo, hi, env)
    if type(part) is int:
        runs.append((hi, part))
    else:
        runs.extend(part)


def _compile(node, lo, hi, env):
    """Return a packed polynomial or a list of (exclusive end, polynomial)."""
    if type(node) is int:
        return node
    if type(node) is str:
        return env[3] if node == "x" else env[4]
    if node[0] != "if":
        fn = _OP[node[0]]
        left = _compile(node[1], lo, hi, env)
        right = _compile(node[2], lo, hi, env)
        if type(left) is int and type(right) is int:
            return fn(left, right)
        return _merge(left, right, fn)

    _, var, rel, u, v, w, yes, no = node
    a, b, d = env[0], env[1], env[2]
    rounded = var == "y"
    if hi-lo == 1 or (rounded and not a) or not (u or v):
        t = (a*lo+b)//d if rounded else lo
        arm = yes if _TEST[rel]((u*t+v)*t+w, 0) else no
        return _compile(arm, lo, hi, env)
    if rounded and a < 0:
        # Test against the nondecreasing -y. Leave the output y untouched.
        a, b, v = -a, d-1-b, -v

    # Reduce to equality or an inclusive sublevel set. For integer P,
    # the complement of P <= 0 is 1-P <= 0.
    exact = rel == "==" or rel == "!="
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel == "<" or rel == ">=":
        w += 1
    if u < 0 or (not u and v < 0):
        u, v, w = -u, -v, -w
        if not exact:
            w += 1
            yes, no = no, yes

    if not u:
        q, rem = divmod(-w, v)
        if exact and rem:
            return _compile(no, lo, hi, env)
        spans = ((q if exact else None, q+1),)
    else:
        # (2u*t + v)^2 <= v^2 - 4u*w. Equality also needs a square
        # discriminant and integral roots, which can be nonadjacent.
        disc = v*v - 4*u*w
        if disc < 0:
            return _compile(no, lo, hi, env)
        s = isqrt(disc)
        h = 2*u
        if exact:
            if s*s != disc:
                return _compile(no, lo, hi, env)
            spans = []
            q, rem = divmod(-v-s, h)
            if not rem:
                spans.append((q, q+1))
            if s:
                q, rem = divmod(-v+s, h)
                if not rem:
                    spans.append((q, q+1))
        else:
            spans = ((-((v+s)//h), (s-v)//h+1),)

    runs = []
    at = lo
    for start, stop in spans:
        if rounded:
            # First x with floor((a*x+b)/d) >= z is ceil((d*z-b)/a).
            if start is not None:
                start = -((b-d*start)//a)
            stop = -((b-d*stop)//a)
        if start is None or start < at:
            start = at
        if stop > hi:
            stop = hi
        if start >= stop:
            continue
        if start == lo and stop == hi:
            return _compile(yes, lo, hi, env)
        if at < start:
            _append(runs, no, at, start, env)
        _append(runs, yes, start, stop, env)
        at = stop
    if not runs:
        return _compile(no, lo, hi, env)
    if at < hi:
        _append(runs, no, at, hi, env)
    return runs


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n*expr
    if type(expr) is str:
        if expr == "x":
            return n*(n-1)//2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n == 1:
        return _compile(expr, 0, 1, (a, b, d, 0, b//d))

    # Every step is floor(a/d) or one greater. If the two endpoints
    # force only one step size, substitute the exact line at the leaves.
    step, rem = divmod(a, d)
    base, phase = divmod(b, d)
    rise = (rem*(n-1) + phase)//d if rem else 0
    y = _Y
    if not rise or rise == n-1:
        a, b, d = step + bool(rise), base, 1
        y = a*_X + b

    runs = _compile(expr, 0, n, (a, b, d, _X, y))
    if type(runs) is int:
        return _prefix(n, runs, a, b, d, total)

    answer = start = previous = 0
    for i, (end, p) in enumerate(runs):
        if p != previous:
            if end == start+1 or (start and p.bit_length() >= 4*_W
                    and previous.bit_length() < 4*_W
                    and (end == n or runs[i+1][1].bit_length() < 4*_W)):
                answer += _correction(start, end, p-previous, a, b, d, total)
            else:
                if start:
                    answer += _prefix(start, previous-p, a, b, d, total)
                previous = p
        start = end
    return answer + _prefix(n, previous, a, b, d, total)
