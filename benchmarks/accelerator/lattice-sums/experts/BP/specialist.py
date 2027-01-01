"""First moment of the markers on two drifting guides.

Let S and L be the small and large areas, E = L-S and T(y) = y*(y+1).
While the guide displacement is below a tile, two row indices can differ
by at most one. For z = y+1 the extra marker contributes E*(z²-y²).
For z = y-1 it contributes E*((y+1)²-(z+1)²). Both formulas
vanish on a tie. Including the small marker, the moment is

    S + (L+S)*y - E*z + c*(T(y) - T(z))

where c is -E when the second coordinate is larger, +E when smaller.
Only c changes at the crossing. Compute each quadratic sum and its
prefix correction together, sharing one Euclidean reduction per guide.
"""


def _moment(n, m, a, b, d, linear, weight):
    """Sum linear*y + weight*T(y), reversing the weight on the first m ticks."""
    v, b = divmod(b, d)
    h = (a*(n-1)+b)//d
    last = v+h
    answer = n*last*(linear+weight*(last+1))
    if m:
        short = (a*(m-1)+b)//d
        row = v+short
        answer -= 2*m*weight*row*(row+1)
        m = short
    if not h:
        return answer

    # Start each interval at its final row. For level v+j, subtract the
    # jump linear+2*weight*(v+j+1) over the positions below row v+j+1.
    # Their count is floor((d*j+offset)/a), for 0 <= j < h.
    offset = d-b+a-1
    D = -2*weight*(v+1)
    A, B, C = D-linear, -weight, 0
    n = h

    # The full residual charge is y*(A+2*B*x+C*y). Subtract twice the
    # same form with D replacing A over the first m positions. The first
    # inverse pitch rounds to four for both guides, even with the drift.
    u, rem = 4, d-4*a
    while n > 2:
        d, a, b = a, rem, offset
        # y = u*x + floor((a*x+b)/d). If a is negative, negate y.
        if a < 0:
            u, a, b = -u, -a, d-1-b
            A, D, B = -A, -D, -B
        v, b = divmod(b, d)
        h = (a*(n-1)+b)//d
        edge = v+h
        j = B+C*u
        t = n*(n-1)//2
        answer += ((A+C*edge)*(n*edge+u*t)
                   + (B+j)*(edge*t+u*(t*(2*n-1)//3)))
        if m:
            short = (a*(m-1)+b)//d
            edge = v+short
            t = m*(m-1)//2
            answer -= 2*((D+C*edge)*(m*edge+u*t)
                         + (B+j)*(edge*t+u*(t*(2*m-1)//3)))
            m = short
        if not h:
            return answer

        # The jump at level k above the affine baseline is
        # A+C*(2*v+1)+2*C*k+2*j*x. Summing its negative over x below
        # the prefix length gives the next quadratic in k and that length.
        # Both intervals have the same prefix length at each shared level.
        change = j-C*(2*v+1)
        A, D, B, C = change-A, change-D, -C, -j
        n, offset = h, d-b+a-1
        if n <= 2:
            break
        # The nearest quotient at least halves the divisor on each step.
        u, rem = divmod(d, a)
        if rem+rem > a:
            u, rem = u+1, rem-a

    # Evaluate the last one or two prefix lengths directly.
    length = offset//a
    term = C*length
    answer += length*(A+term - (2*(D+term) if m else 0))
    if n == 2:
        length = (offset+d)//a
        term = 2*B+C*length
        answer += length*(A+term - (2*(D+term) if m == 2 else 0))
    return answer


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, _ = right
    small, large = no[0], yes[0]
    if n == 1:
        row = b//d
        return (small if row == q//d else large)*(2*row+1)
    # The absolute guide separation is abs(gap - drift*x). A tie at
    # exactly zero belongs to the initial run. A full tile forces a warning.
    gap, drift = abs(q-b), abs(p-a)
    cut = gap//drift+1
    answer = 0
    if n > cut:
        end = (gap+d+drift-1)//drift
        if n > end:
            # From end on, every tick is a warning. Charge large markers
            # everywhere, then correct the first end ticks. The reference
            # pitch is odd, so its remainders permute 0..d-1 per period.
            # One period sums 2*y+1 to a*(d-1)+2*b+1. Each subsequent
            # period increases every row by a, including the final fragment.
            runs, rest = divmod(n, d)
            answer = large*runs*(2*b+1+a*(n+rest-1))
            if rest:
                answer += cubic(rest, a, b, d, yes)
            n, small, large = end, small-large, 0
    else:
        cut = 0

    if a < 0:
        # Complementing the integer coordinates maps each row to -1-y.
        # This preserves inequality and negates both signed centers.
        a, b, p, q = -a, -1-b, -p, -1-q
        small, large = -small, -large
    extra = large-small
    c = extra if b > q else -extra
    if cut:
        c = -c
    answer += n*small
    answer += _moment(n, cut, a, b, d, small+large, c)
    answer += _moment(n, cut, p, q, d, -extra, -c)
    return answer
