"""Exploit the four reflections of the book cover guides.

Write i=x-cx, j=y-cy and A=cx+1, B=cy+1. The three distinct guides
act on |i|, |j|. Averaging the charge (A+i)(B+j)(A+B+i+j) over the
four choices of signs leaves just K + B*i² + A*j², where K=A*B*(A+B).
Thus a cubic charge requires only second moments on one quadrant.
Its three edges need at most three cubic floor sums in total.
The diagonal guide is not symmetric under exchanging i and j, so the
two moments must stay separate.
"""


def _part(first, last, u, v, reach, A, B, K, cubic):
    """Six times the quadrant sum for i=first..last and j=1..t."""
    n = last-first+1
    if n <= 0:
        return 0
    intercept = reach-u*first
    # At i=first+x, t=floor((intercept-u*x)/v). The scaled column
    # sum is 6*(K+B*i²)*t + A*t*(t+1)*(2*t+1).
    const = 6*(K+B*first*first)+A
    if n <= v:
        top = intercept//v
        if n <= 2:
            result = top*(const + A*top*(3+2*top))
            if n == 2:
                top = (intercept-u)//v
                result += top*(const + 6*B*(2*first+1) + A*top*(3+2*top))
            return result
        # The nearly diagonal guide can round to a straight line for
        # many columns. If the endpoint slope is integral, interpolation
        # keeps the fractional error in [0,1) throughout the interval.
        step, rem = divmod((intercept-u*(n-1))//v - top, n-1)
        if not rem:
            pairs = n*(n-1)//2
            squares = pairs*(2*n-1)//3
            # Factor out t and sum t, x*t and x²*t.
            a = const + A*top*(3+2*top)
            b = 12*B*first + A*step*(3+4*top)
            c = 6*B + 2*A*step*step
            return (a*(top*n+step*pairs) + b*(top*pairs+step*squares)
                    + c*(top*squares+step*pairs*pairs))
    weights = (0, 0, const, 0, 12*B*first, 3*A, 0, 6*B, 0, 2*A)
    return cubic(n, -u, intercept, v, weights)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    a, b, h1 = rules[0]
    l1, h2 = rules[1][2], rules[2][2]
    R = (h1+l1)//2
    A = 1 + (h1-h2)//(2*a)
    B = 1 + (h2-l1)//(2*b)
    K = A*B*(A+B)
    extent = R//a

    # Radius one leaves only the target and its four axial neighbors.
    # A very small cover can clip individual neighbors.
    if extent == 1:
        total = K
        if A > 1:
            total += (A-1)*B*(A+B-1)
        if A < width:
            total += (A+1)*B*(A+B+1)
        if B > 1:
            total += A*(B-1)*(A+B-1)
        if B < height:
            total += A*(B+1)*(A+B+1)
        return total

    # Otherwise extent <= floor((37/35)*0.40*shorter span). Each
    # side of the target has at least floor(0.44*shorter span) cells.
    # Sum both axes and count the origin once. The four points at
    # axial distance i contribute 4*K + 2*(A+B)*i².
    axes = (4*extent+1)*K + (A+B)*extent*(extent+1)*(2*extent+1)//3

    # The positive quadrant has the three successive upper bounds
    # (R-b*i)/a, (S-p*i)/q, (R-a*i)/b. The middle slope lies between
    # the others. It is looser on both axes but tighter at i=j, since
    # S/(p+q) < R/(a+b) for the supplied Pythagorean triples.
    p, q, h5 = rules[8]
    S = (h5+rules[9][2])//2
    first_cut = (a*S-q*R)//(a*p-b*q)
    last_cut = (q*R-b*S)//(a*q-b*p)
    inner = _part(1, first_cut, b, a, R, A, B, K, cubic)
    inner += _part(first_cut+1, last_cut, p, q, S, A, B, K, cubic)
    inner += _part(last_cut+1, extent, a, b, R, A, B, K, cubic)
    return axes + 4*inner//6
