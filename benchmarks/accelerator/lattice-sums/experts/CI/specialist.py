"""Fabric allowance from signed shrinkage estimates.

Both quotes reserve the nominal length minus the shop shift. A fixed
strip is added on disagreement. The unrounded shop lead starts between
zero and one and decreases strictly. Until it vanishes, the indicator
of disagreement is y-z. After the crossing it is z-y until the mill
leads by a whole tick, then it is always one.

Let F(N,a,b,d) sum floor((a*x+b)/d) for 0 <= x < N. Split the line as
u*x + v + floor((t*x+s)/d), with 0 <= s < d and abs(t) <= d/2.
Write h = floor((t*N+s)/d). Start with the residual rectangle N*h.
For t > 0, subtract the first x reaching each level j+1 up to h.
Those corrections sum to F(h,-d,s-d,t), since -ceil(w) = floor(-w).
For t < 0, add the first x reaching each level -j-1 down to h.
These are floor((d*j+s)/(-t))+1, giving F(-h,d,s-t,-t).
An extra level reached only at N cancels exactly. The next line is
independent of N, so all prefixes share one descent. Each step at
least halves the divisor, with no retained state.
"""


def _one(n, a, b, d):
    """Twice F, stopping at the last included column for a single prefix."""
    out = 0
    while n > 1:
        u, t = divmod(a, d)
        v, s = divmod(b, d)
        if t+t > d:
            u += 1
            t -= d
        h = (t*(n-1)+s)//d
        out += n*(u*(n-1)+2*(v+h))
        if h < 0:
            n, a, b, d = -h, d, s-t, -t
        elif h:
            n, a, b, d = h, -d, s-d, t
        else:
            return out
    return out + 2*(b//d) if n else out


def _prefixes(m, k, n, a, b, d):
    """Twice F at m <= k and an optional third prefix n, in any order."""
    left = right = full = 0
    while k > 1:
        u, t = divmod(a, d)
        v, s = divmod(b, d)
        if t+t > d:
            u += 1
            t -= d
        # N*(u*N+c+2*h) combines the affine sum and the rectangle.
        # Evaluating h at N also maps a finished prefix of zero to zero.
        c = 2*v-u
        f, g = (t*m+s)//d, (t*k+s)//d
        left += m*(u*m+c+2*f)
        right += k*(u*k+c+2*g)
        if n:
            h = (t*n+s)//d
            full += n*(u*n+c+2*h)
            n = abs(h)
        if t < 0:
            m, k, a, b, d = -f, -g, d, s-t, -t
        else:
            m, k, a, b, d = f, g, -d, s-d, t
    if k:
        # Absolute residual heights preserve m <= k. At k == 1
        # both unfinished prefixes therefore contain just x = 0.
        first = 2*(b//d)
        right += first
        if m:
            left += first
    if n:
        full += _one(n, a, b, d)
    return left, right, full


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Return the reservation for the shop and mill disagreement rule."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    strip = yes[0] - no[0]
    # Ten ticks per millimetre give 10 * n*(n-1)/2 extra ticks.
    nominal = n*(no[0] + 5*(n-1))
    if n <= 2:
        y, z = b//d, q//r
        if n == 2:
            y += (a+b)//d
            z += (p+q)//r
        return nominal + strip*(y-z) - y

    # In shop numerator units the initial lead is at least floor(.30*d)-1
    # and falls by less than 721 per mark. Avoid the cross products on
    # short jobs. Otherwise the scaled lead is exactly B-A*x.
    if 721*(n-1) < 3*d//10-1:
        m = n
    else:
        A, B = p*d-a*r, b*r-q*d
        m = (B+A-1)//A
    if n <= m:
        y = _one(n, a, b, d)
        z = _one(n, p, q, r)
        return nominal + (strip*(y-z)-y)//2

    k = min(n, (B+d*r+A-1)//A)
    # Only the first k mill predictions matter. For a longer shop sum
    # reduce to the shortest residue period. The common factor is the
    # low set bit because d is a power of two and 0 < abs(a) < d.
    # Dividing b with floor leaves each whole tick unchanged.
    extra = tail = 0
    if n > k:
        g = a & -a
        if g > 1:
            a, b, d = a//g, b//g, d//g
        tail = n
        if n >= d:
            # In each full period the residues are a permutation of
            # 0..d-1. Sum the affine numerator from tail through n-1
            # and subtract the mean residue (d-1)/2 before division.
            blocks, tail = divmod(n, d)
            extra = blocks*(a*(n+tail-1) + 2*b + 1-d)
    ym, yk, yt = _prefixes(m, k, tail, a, b, d)
    zm, zk, _ = _prefixes(m, k, 0, p, q, r)
    shop = yk if n == k else yt+extra
    # Doubled disagreement count from the two opposite signed gaps
    # on [0,m), [m,k), followed by a guaranteed strip on [k,n).
    changes = 2*(ym-zm) + zk-yk + 2*(n-k)
    return nominal + (strip*changes-shop)//2
