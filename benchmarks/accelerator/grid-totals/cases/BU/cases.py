"""Four offset regions where reflection cancels cubic contributions."""


def _cube(a, b, c, extra=0):
    """Coefficients of (a*x + b*y + c)**3 + extra."""
    return (c**3 + extra, 3*a*c*c, 3*b*c*c, 3*a*a*c, 6*a*b*c, 3*b*b*c,
            a**3, 3*a*a*b, 3*a*b*b, b**3)


def _diamond():
    # Keep |x-19| <= 5 and 2|x-19| + 3|y-11| <= 17. The heights
    # at distances 0 through 5 from the middle column follow by
    # dividing the remaining allowance by three and counting both signs.
    rows = ((-1, 0, -14), (2, 3, 88), (-2, -3, -54),
            (2, -3, 22), (-2, 3, 12))
    count = 11 + 2*(11+9+7+7+5)
    # Reflection about (19,11) negates 2*x-3*y-5. Each point, including
    # the fixed centre, contributes seven after averaging with its image.
    return ("Clipped diamond", 25, 19, rows, _cube(2, -3, -5, 7), 7*count)


def _crossed(k):
    # Reflection sends (x,y) to (sx-x, sy-y). The offset box is
    # invariant. For even k neither coordinate of its centre is integral.
    sx, sy = 5*k+3, 3*k+1
    box = ((-1, 0, -2*k), (1, 0, 3*k+3),
           (0, -1, -k), (0, 1, 2*k+1))

    def pair(a, b, x, y):
        # Pair the supporting line through (x,y) with its reflected line.
        w = a*x+b*y
        return ((a, b, w), (-a, -b, w-a*sx-b*sy))

    # The first two normals have determinant one. Their upper edges
    # intersect exactly at a lattice point despite their tiny slope gap.
    # At column offsets -d and d-1 they round to different heights.
    d = k//8+3
    rows = (box + pair(d-1, d, 11*k//4, 3*k//2+1)
            + pair(d-2, d-1, 11*k//4, 3*k//2+1)
            + pair(7, -11, 11*k//4, 5*k//4))
    # 3*sx-5*sy=4, so 13*(3*x-5*y-2) and its cube change sign.
    return ("Nearly parallel reflected edges", 10*k, 8*k, rows,
            _cube(39, -65, -26), 0)


def _missing(k, t):
    # Opposite corners are (2k+4,2k-2) and (4k+4,4k-4).
    # The base x-y-7 changes sign under reflection and equals one at
    # the upper corner. Equal cuts at distance t would leave sum zero.
    d = 10**15
    rows = ((-1, 0, -2*k-4), (1, 0, 4*k+4),
            (0, -1, 2-2*k), (0, 1, 4*k-4),
            (-d, -d, -d*(4*k+2+t)+d-1), (d, d, d*(8*k-t)-1))
    # The final minus one removes the whole upper diagonal at distance t.
    # Moving i left and t-i down gives base 1+t-2*i for i=0..t.
    # The odd moments of t-2*i vanish and its squares sum to
    # t*(t+1)*(t+2)/3. Thus the removed cubes sum to (t+1)**3.
    return ("One extra diagonal removed", 5*k, 6*k, rows,
            _cube(1, -1, -7), -(t+1)**3)


def _threads(k, n):
    # Centre a box with half widths 7n and 5n on (7k+1,5k).
    # The upper bounds here come from the grid itself. The two scaled
    # inequalities leave exactly three levels of u=5*x-7*y-5.
    a, b = 7*k+1, 5*k
    g = 10**14
    rows = ((-1, 0, 7*n-a), (0, -1, 5*n-b),
            (5*g, -7*g, 7*g-1), (-5*g, 7*g, -3*g-1))
    # Relative to the centre, u=0 has points (7j,5j), -n <= j <= n.
    # For u=1 add (3,2) and omit j=n. Reflection gives u=-1.
    # (u+1)**3-3 is -2 at zero. Each outer pair scores 5-3=2.
    want = -2*(2*n+1) + 2*(2*n)
    return ("Three lattice lines", a+7*n+1, b+5*n+1, rows,
            _cube(5, -7, -4, -3), want)


def cases():
    return (_diamond(), _crossed(10**14), _missing(10**14-17, 37),
            _threads(7*10**13, 10**13+19))
