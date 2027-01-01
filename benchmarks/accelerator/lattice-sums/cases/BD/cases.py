"""Exact cubic controls for scaled floor lines, including negative offsets."""


def _lift(a, b, d, k):
    # The extra k-1 cannot carry a remainder across k*d, even for b < 0.
    # The reduced intercept is floor((k*b+k-1)/k), which can be negative.
    return k*a, k*b+k-1, k*d


def _cube(a, b, c):
    """Coefficients of (a*x + b*y + c)**3."""
    return (c**3, 3*a*c*c, 3*b*c*c, 3*a*a*c, 6*a*b*c, 3*b*b*c,
            a**3, 3*a*a*b, 3*a*b*b, b**3)


def _sum(n, a, b):
    # Sum (a*j+b)**3 over 0 <= j < n. The first three power sums
    # are t, t*(2*n-1)/3 and t*t.
    t = n*(n-1)//2
    return n*b**3 + 3*a*b*b*t + a*a*b*t*(2*n-1) + a**3*t*t


def _negative():
    # The remainder u of -3*x-2 modulo 7 runs through 5,2,6,3,0,4,1.
    # Adding three advances the floor iff u >= 4. The two cube bases
    # simplify to -u and 5-u. Take 17 full blocks and the first four.
    head = (-5)**3 + 3**3 + (-6)**3 + 2**3
    rest = 5**3 + (-4)**3 + 4**3
    return ("Negative offset with seven residues", 123,
            _lift(-3, -2, 7, 11), "<", _lift(-3, 1, 7, 13),
            _cube(3, 7, 2), _cube(3, 7, 7), 17*(head+rest)+head)


def _sparse():
    # Removing x leaves floors of (x-2)/m and (x-3)/m. Only x=m*j+2
    # triggers the first cube, with y=x+j. Replace those terms of the
    # ordinary sum using bases 17-50*j and -1-m*j.
    n = 10**15
    m = 10_000_019
    hits = (n-3)//m + 1
    amount = _sum(n, -1, 1) + _sum(hits, -50, 17) - _sum(hits, -m, -1)
    return ("First sparse hit at position two", n,
            _lift(m+1, -2, m, 70_000_043), ">",
            _lift(m+1, -3, m, 83_000_009),
            _cube(50, -50, 17), _cube(-1, 0, 1), amount)


def _crossing():
    # Both rates are negative. The right line adds (x-1)/(5*m) to
    # the left, so the fractions coincide at x=1. For x=5*j+i write
    # -3*i = 5*f+u. Then y=f-3*j and z-y=floor((m*u+x-1)/(5*m)).
    # Equality holds below x=1+(5-u)*m except for the first point x=0.
    m = 10**12 + 39
    n = 4*m + 31
    amount = (-7)**3 - 9**3  # restore the initial mismatch
    for i in range(5):
        f, u = divmod(-3*i, 5)
        count = (n+4-i)//5
        stop = (min(n, 1+(5-u)*m)+4-i)//5
        miss = -2*i-f-7
        amount += _sum(count, -7, miss) - _sum(stop, -7, miss)
        amount += _sum(stop, -1, i+2*f+9)
    k = 10**14
    return ("Descending lines cross at one", n,
            (-3*k, 0, 5*k), "!=", (127*(1-3*m), -127, 635*m),
            _cube(-2, -1, -7), _cube(1, 2, 9), amount)


def _reflected():
    # y=floor(x/2+x/(2*h)), z=floor(x/2+x/(2*h)+1/2).
    # In the first half even x match and odd x miss. Reflection to
    # 2*h-1-x reverses parity and preserves the decision. The paired
    # values of x-2*y are (0,-1) for matches and (1,0) for misses.
    # Their cube bases are respectively (20,-20) and (-18,18).
    h = 1 << 45
    return ("Reflected cubes cancel", 2*h,
            _lift(h+1, 0, 2*h, 13), "==", _lift(h+1, h, 2*h, 11),
            _cube(40, -80, 20), _cube(-36, 72, 18), 0)


def cases():
    return _negative(), _sparse(), _crossing(), _reflected()
