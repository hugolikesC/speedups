"""Four paired-floor controls proved by cancellation along progressions.

If a charge is H(x+s)-H(x), its sum from x=0 to n-1 is the sum of
H on [n,n+s) minus the sum on [0,s). Each residue modulo s contributes
only its two endpoints. The last control uses this rule on two clipped
progressions selected by a changing phase.
"""


def _jump(u, v, w, h):
    """Expand (t+h)^4-t^4 for t=u*x+v*y+w in the ten cubic coefficients."""
    a = (w+h)**4 - w**4
    b = 4*((w+h)**3 - w**3)
    c = 6*((w+h)**2 - w**2)
    e = 4*h
    return (a, b*u, b*v, c*u*u, 2*c*u*v, c*v*v,
            e*u**3, 3*e*u*u*v, 3*e*u*v*v, e*v**3)


def _walk(label, n, left, s, carry, u, v, w, tilt=False):
    # Y(x+s) = z+carry. The residual shift has magnitude less than d,
    # so z-y is zero or the sign of the shift. The two charges are
    # therefore the exact increments of H(x) = (u*x+v*Y(x)+w)^4.
    a, b, d = left
    shift = a*s-carry*d
    right = (a, b+shift, d)
    if tilt:
        # Adding x/n to an integer numerator cannot change its quotient
        # rounded down, even for a negative numerator, since 0 <= x/n < 1.
        right = (a*n+1, (b+shift)*n, d*n)
    sign = 1 if shift > 0 else -1
    rel = "<" if shift > 0 else ">"
    h = u*s+v*carry
    yes, no = _jump(u, v, w, h+v*sign), _jump(u, v, w, h)

    def edge(x):
        return (u*x+v*((a*x+b)//d)+w)**4

    answer = sum(edge(n+i)-edge(i) for i in range(s))  # 3 or 7 terms
    return label, n, left, rel, right, yes, no, answer


def _block(n, s, a, b, d):
    # Here H(x) = x*Y(x)^3 and z = Y(x+s). Since 0 < a*s < d, on a
    # tie the charge is s*y^3. Otherwise it is (x+s)*(y+1)^3-x*y^3.
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 0, s)
    no = (s, 1, 3*s, 0, 3, 3*s, 0, 0, 3, s)

    def edge(x):
        # At most one rise in this s-wide block. Sum the indices before
        # and after the first possible rise by the arithmetic series.
        y, rem = divmod(a*x+b, d)
        k = min(s, (d-rem+a-1)//a)
        first = k*(2*x+k-1)//2
        last = (s-k)*(2*x+k+s-1)//2
        return first*y**3 + last*(y+1)**3

    return ("Wide stride with one rise", n, (a, b, d), "==", (a, b+a*s, d),
            yes, no, edge(n)-edge(0))


def _drift(m):
    # With x=9*j+i, 0<=i<9, the right numerator in ninths is
    # x+(x-m)/m. The added fraction traverses [-1,0), [0,1), [1,2).
    # Disagreements occur only at x=9*j before m, and x=9*j+8 from
    # 2*m onwards. The extra charge steps from (x,y) to (x+9,y+1).
    n = 3*m
    left, right = (1, 0, 9), (m+1, -m, 9*m)
    no = _jump(1, 0, 0, -1)  # (x-1)^4-x^4, paid everywhere
    extra = _jump(1, -3, 2, 6)
    yes = tuple(a+b for a, b in zip(no, extra))
    # j runs over [0,ceil(m/9)) and [floor(2*m/9),floor(3*m/9)).
    # The fourth powers at those endpoints use x-3*y+2 = 6*j+i+2.
    stop, start, end = (m+8)//9, 2*m//9, n//9
    answer = (1-(n-1)**4 + (6*stop+2)**4 - 2**4
              + (6*end+10)**4 - (6*start+10)**4)
    return "Drifting edge residues", n, left, "!=", right, yes, no, answer


def cases():
    """Return four labelled inputs with their exact signed sums."""
    k = (10**15-1)//3
    # In the descending case, before rounding, 2*x+3*y-4 equals x/k-3.
    # Flooring y removes less than three from this expression, so the
    # endpoint powers remain small despite large signed cubic terms.
    return (
        _walk("Three tilted chains", 157, (5, -19, 17), 3, 0, 1, -2, 1, True),
        _walk("Descending cancellation", 10**15, (1-2*k, k, 3*k),
              7, -4, 2, 3, -4),
        _block(720_000_000_000_039, 333_331, 500_000_003,
               -55_000_000_000_123, 200_000_000_000_039),
        _drift(90_000_000_000_007),
    )
