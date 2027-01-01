"""Second moment of the moving spotlight.

Shift both columns by the integer cue. Reflect decreasing tracks so that
both move forward. Equality and squared distance survive both operations.

Write F(t) = t(t-1)(2t-1)/6. Then F(t+1)-F(t) = t² even for negative
columns. While the second center leads by less than a column, z is y
or y+1. With pulse P and increment E the exposure is exactly

    P y² + E F(y) - E F(z).

While the second center trails by less than a column, z is y or y-1.
Now the exposure is (P-E)y² - E F(y) + E(F(z)+z²). The tracks start
within one column, cross once and then separate permanently. Thus two
pairs of cubic moments and a final square moment suffice. Each moment
can start at its own local origin because the score uses only columns.
Two exchanges of the time and column axes reduce a moment to a sum
over much shorter lengths. A straight sequence of lengths has a closed
form. Otherwise one cubic callback handles the remaining rounding.
"""


def _moment(n, a, b, d, A, B, cubic):
    """Sum W(y) = A F(y) + B y² for one increasing track."""
    v, phase = divmod(b, d)
    h = (a*(n-1) + phase) // d
    last = v+h
    total = n * (A*last*(last-1)*(2*last-1)//6 + B*last*last)
    if not h:
        return total

    # Start with the last column everywhere. Each transition v+j to
    # v+j+1 restores the preceding samples by subtracting its increment
    # times its arrival time L(j) = floor((d*j+offset)/a).
    # The increment is A*j² + 2*beta*j + gamma.
    offset = d-phase+a-1
    beta = A*v+B
    gamma = v*(beta+B)+B
    if h == 1:
        return total - gamma*(offset//a)

    # Both velocities are close to 1, 3, 5 or 7 columns per 64 samples.
    # Remove the nearest integer part of the reciprocal pitch. For a
    # negative remainder, reflect the residual floor to keep it increasing.
    u, rem = divmod(d, a)
    q, f = divmod(offset, a)
    sign = 1
    if rem+rem > a:
        u, rem, f, sign = u+1, a-rem, a-1-f, -1
    height = (rem*(h-1)+f)//a

    # L(j) = u*j+q+sign*floor((rem*j+f)/a). Use height throughout,
    # then put back the missing prefixes of the quadratic increments.
    pairs = h*(h-1)//2
    squares = pairs*(2*h-1)//3
    mass = A*squares + 2*beta*pairs + gamma*h
    weighted = pairs*(A*pairs+gamma) + 2*beta*squares
    total -= u*weighted + (q+sign*height)*mass
    if not height:
        return total

    # Prefix of length m costs A F(m) + beta*m² + (gamma-beta)*m.
    # The missing lengths are m(i)=floor((a*i+origin)/rem).
    origin = a-f+rem-1
    if height == 1:
        m = origin//rem
        return total + sign*(A*m*(m-1)*(2*m-1)//6 + m*(beta*(m-1)+gamma))

    # The next rate is often almost integral. If the endpoint residuals
    # stay inside [0,rem), all lengths lie on an arithmetic progression.
    # Twice its mean is w, twelve times its variance is V. Odd moments
    # about the mean vanish by symmetry, giving the sum through degree 3.
    first, phase = divmod(origin, rem)
    step = (a+rem//2)//rem
    linear = A + 6*(gamma-beta)
    square = 2*beta-A
    if 0 <= phase+(height-1)*(a-step*rem) < rem:
        w = 2*first + (height-1)*step
        V = step*step*(height*height-1)
        cost = height*(A*w*(w*w+V) + square*(3*w*w+V) + 2*linear*w)//24
    else:
        coefficients = (0, 0, linear, 0, 0, 3*square, 0, 0, 0, 2*A)
        cost = cubic(height, a, origin, rem, coefficients)//6
    return total + sign*cost


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    pulse, normal = yes[5], no[5]
    cue = -no[2]//(2*normal)
    b -= cue*d
    q -= cue*r
    if n <= 2:
        y = b//d
        score = y*y*(pulse if y == q//r else normal)
        if n == 2:
            y = (a+b)//d
            score += y*y*(pulse if y == (p+q)//r else normal)
        return score

    # Negate the integer columns exactly, including marks on a boundary.
    if a < 0:
        a, b, p, q = -a, d-1-b, -p, r-1-q
    gap = q*d-b*r
    rate = abs(p*d-a*r)
    extra = pulse-normal
    if gap > 0:
        A, B, C = extra, pulse, 0
    else:
        gap = -gap
        A, B, C = -extra, normal, extra

    # Reflection shifts the real gap by less than 1/d, far below the
    # starting separation of at least 1/4. In units of 1/(d*r) that
    # separation now shrinks by rate per sample until the first cut.
    cut = min(n, (gap+rate-1)//rate)
    total = _moment(cut, a, b, d, A, B, cubic)
    total += _moment(cut, p, q, r, -A, C, cubic)
    if cut < n:
        # The lead changes hands. B-A and C+A move the square terms
        # to the other pair of coefficients in the two identities above.
        stop = min(n, (gap+d*r+rate-1)//rate)
        width = stop-cut
        total += _moment(width, a, b+a*cut, d, -A, B-A, cubic)
        total += _moment(width, p, q+p*cut, r, A, C+A, cubic)
        if stop < n:
            total += _moment(n-stop, a, b+a*stop, d, 0, normal, cubic)
    return total
