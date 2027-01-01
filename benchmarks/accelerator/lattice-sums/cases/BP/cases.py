"""Four exact controls in which rapidly alternating comparisons stop.

Write each index as 2k or 2k+1. Each comparison then stays fixed over
one or more known intervals of k, even for a schedule of 10**15 indices.
"""


def _cubes(n):
    """Sum k cubed for 0 <= k < n."""
    return (n*(n-1)//2)**2


def _offset(n):
    """Sum (3k+1)^3. The quadratic and linear terms sum to 9n²(n-1)."""
    return 27*_cubes(n) + 9*n*n*(n-1) + n


def _small():
    # z is floor(x/2 + 1/2 + x/100). Odd indices always differ.
    # Even indices tie only at x < 50, so exactly 25 of them charge
    # (1+x+y)^3. Elsewhere x-2y charges one for odd and zero for even.
    n = 137
    yes = (1, 3, 3, 3, 6, 3, 1, 3, 3, 1)
    no = (0, 1, -2, 0, 0, 0, 0, 0, 0, 0)
    return ("Even ties stop at fifty", n, (1, 0, 2), "==", (51, 50, 100),
            yes, no, _offset(25) + n//2)


def _negative(m, pairs):
    # For even m and 2*pairs >= m, z rounds -x/2 - (x+1)/(2m) down.
    # It falls below y at every even index. An odd x ties through m-1
    # inclusive, where the second line hits an exact negative integer.
    # Each positive -y from 1 to pairs occurs twice. On the first m/2
    # odd indices, replace (k+1)^3 by (x+y)^3 = k^3. This telescopes.
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 0, -1)
    no = (0, 0, 0, 0, 0, 0, 1, 3, 3, 1)
    total = 2*_cubes(pairs+1) - (m//2)**3
    return ("Last negative half step", 2*pairs+1, (-1, 0, 2), ">",
            (-m-1, -1, 2*m), yes, no, total)


def _cross(h):
    # z rounds x/2 + (x-2h)/(4h) down. The phases cross at 2h.
    # Even x=2k disagree for k<h or k>=3h. Odd x=2k+1 disagree
    # for k>=2h. Thus the alternating disagreements switch parity
    # around a long interval of ties, then every position differs.
    # Pay -x throughout. Add (x+y)^3 only on disagreements.
    n = 10*h
    yes = (0, -1, 0, 0, 0, 0, 1, 3, 3, 1)
    no = (0, -1, 0, 0, 0, 0, 0, 0, 0, 0)
    even = 27*(_cubes(h) + _cubes(5*h) - _cubes(3*h))
    odd = _offset(5*h) - _offset(2*h)
    return ("Alternation changes parity", n, (1, 0, 2), "!=",
            (2*h+1, -2*h, 4*h), yes, no, even + odd - n*(n-1)//2)


def _cancel(m):
    # Perturb 99x/2 by +x/(2m) and -(x+1)/(2m+2). For odd m the
    # unrounded gap reaches one exactly at x=m. In [0,2m) even x
    # always have y>z, and odd x tie exactly when x<m.
    # Q=(2y-99x)^3 vanishes at even x. On odd x it is -1 before m
    # and +1 thereafter. The rules -2-Q and 1+Q yield one per even
    # index, minus one per early odd index and two per late odd index.
    q = (-99**3, 6*99**2, -12*99, 8)
    yes = (-2, 0, 0, 0, 0, 0) + tuple(-v for v in q)
    no = (1, 0, 0, 0, 0, 0) + q
    early = m//2
    return ("Large slopes and tiny residuals", 2*m, (99*m+1, 0, 2*m), "<=",
            (99*(m+1)-1, -1, 2*(m+1)), yes, no, m - early + 2*(m-early))


def cases():
    return (_small(),
            _negative(4*10**14+2, 5*10**14-1),
            _cross(10**14),
            _cancel(10**13+1))
