"""Count glow samples from the two rising tips, with no per-column loop.

Use the increasing spans U=1-y and V=1-z. The preview initially has one
extra pixel or none. Once the tips cross, the main span can instead have
one extra pixel until their separation reaches a full row. With m samples
on a mismatch, the cost doubled on these two intervals is respectively

    (m+1)U - (m-1)V + (m-1)(V²-U²)
    (m+1)U - (m-1)V + (m-1)(U²-V²).

Substitute V=U or V=U±1 to check each identity. Each span can be summed
on its own, from the local start of each interval. Beyond those intervals
every column costs m*U, and the odd main rise gives complete residue cycles.
"""


def _quadratic(n, a, b, linear, square, cubic):
    """Sum Q(t) = linear*t + square*t² for t=(a*x+b)//2**24."""
    start = b >> 24
    end = (b + (n-1)*a) >> 24
    h = end-start
    total = n*end*(linear + square*end)
    if not h:
        return total

    # Begin with the final span everywhere. The jump from start+j to
    # start+j+1 first occurs at L(j) = floor((scale*j+offset)/a).
    # Subtract (c+2*square*j)*L(j) for each of the h jumps.
    scale = 1 << 24
    offset = a + scale - 1 - (b & (scale-1))
    c = linear + square*(2*start+1)
    if h == 1:
        return total - c*(offset//a)

    # The reciprocal pitch is close to 3 or 4. Write L(j) as u*j+v
    # plus a signed residual floor starting at zero. Reflect a negative
    # remainder so the residual grows by at most half a unit per jump.
    u, rem = divmod(scale, a)
    v, phase = divmod(offset, a)
    sign = 1
    if 2*rem > a:
        u, rem, phase, sign = u+1, a-rem, a-1-phase, -1
    height = ((h-1)*rem + phase)//a
    pairs = h*(h-1)//2
    mass = h*(c + square*(h-1))
    moment = c*pairs + 2*square*(pairs*(2*h-1)//3)
    total -= u*moment + (v+sign*height)*mass
    if not height:
        return total

    # We used the final residual throughout. Each missing prefix of
    # length k puts back sign*(Q(start+k)-Q(start)). Its length is
    # another floor line. Only this smaller quadratic needs a callback.
    origin = a+rem-1-phase
    reduced_linear = c-square
    if height <= 2:
        k = origin//rem
        total += sign*k*(reduced_linear + square*k)
        if height == 2:
            k = (origin+a)//rem
            total += sign*k*(reduced_linear + square*k)
        return total
    weights = (0, 0, reduced_linear, 0, 0, square, 0, 0, 0, 0)
    return total + sign*cubic(height, a, origin, rem, weights)


def _tail(n, a, b, cubic):
    """Sum complete cycles of the main span, then one short remainder."""
    scale = 1 << 24
    cycles, rest = divmod(n, scale)
    # In a cycle the numerators visit every residue once, since a is
    # odd. Subtract their sum before dividing by scale. Each later
    # cycle increases every span by a, including the partial cycle.
    total = 0
    if cycles:
        first = b + (a-1)*(scale-1)//2
        total = cycles*(first + a*((cycles-1)*(scale//2) + rest))
    if rest:
        total += cubic(rest, a, b, scale, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    return total


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    dy, origin, scale = left
    dz, preview, _ = right
    samples = no[0]
    if n <= 2:
        y = origin >> 24
        total = (1-y)*(1 if y == (preview >> 24) else samples)
        if n == 2:
            y = (origin+dy) >> 24
            total += (1-y)*(1 if y == ((preview+dz) >> 24) else samples)
        return total

    # For an integer numerator w, 1-floor(w/d)=floor((2*d-1-w)/d).
    a, b = -dy, 2*scale-1-origin
    p, q = -dz, 2*scale-1-preview
    gap = origin-preview
    drift = dz-dy
    cut = min(n, (gap+drift-1)//drift)
    extra = samples-1
    total = _quadratic(cut, a, b, samples+1, -extra, cubic)
    total += _quadratic(cut, p, q, -extra, extra, cubic)
    if cut < n:
        stop = min(n, (gap+scale+drift-1)//drift)
        width = stop-cut
        total += _quadratic(width, a, b+a*cut, samples+1, extra, cubic)
        total += _quadratic(width, p, q+p*cut, -extra, -extra, cubic)
        if stop < n:
            return total//2 + samples*_tail(n-stop, a, b+a*stop, cubic)
    return total//2
