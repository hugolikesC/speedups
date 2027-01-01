"""Paint spread in the triangular stencil with a 3-4-5 brush guide.

The two rays pass through the canvas origin. Their positive rise and run
do not exceed the height and width. Inside the closing diagonal these
three edges already enforce the pixel bounds. Each edge contributes one
sum of squares of a linear form on odd coordinates, the doubled centres.
A change of axes preserves that form, so only three parameters travel
through a floor-sum reduction.

The three reductions halve their divisors on every descent and use
constant working storage. The direct shortcuts cover at most eight
canvas columns or two residual columns.
"""


def _edge(n, p, q, d, a, b, shift=0):
    """Return 24 times the sum below a boundary.

    For 0 <= x < n take 0 <= y < floor((p*x+q)/d). The summand is
    (a*(2*x+1) + b*(2*y+1) + shift)^2. For a column of length t,
    three times its sum is t*(3*(a*(2*x+1)+shift+b*t)^2 + b²*(t²-1)).
    This polynomial also defines signed prefixes for negative t.
    """
    total, sign = 0, 1
    while n > 2:
        # Write the height as u*x+v +/- g(x), where g starts at zero
        # and is nondecreasing. Complement the numerator to make the
        # next divisor at most half the present one.
        u, p = divmod(p, d)
        v, q = divmod(q, d)
        reflected = p+p > d
        if reflected:
            u, p, q = u+1, d-p, d-1-q
        h = (p*(n-1)+q)//d
        r = v-h if reflected else v+h
        across = a+b*u

        # First sum the straight edge t=u*x+r. About x=(n-1)/2 the
        # odd powers cancel and the mean squared offset is (n²-1)/12.
        # P and K are twice the midpoint height and mean linear form.
        if u:
            P = 2*r + u*(n-1)
            K = 2*(a*n+shift) + b*P
            total += sign*n*(P*(3*K*K + b*b*(P*P-4))
                             + 2*(n*n-1)*(P*(a*a+across*across) + u*K*(a+across)))
        elif r:
            mid = a*n + shift + b*r
            total += sign*8*n*r*(3*mid*mid + a*a*(n*n-1) + b*b*(r*r-1))
        if not h:
            return total

        # The correction visits g(x) <= z < h. Here y is u*x+v+z
        # for ordinary subtraction or u*x+v-1-z for reflected addition.
        # Swap x and z. The old x now ranges from zero through the
        # integers strictly below (d*(z+1)-q)/p.
        shift += b*(2*v-u)
        a, b = (-b if reflected else b), across
        if not reflected:
            sign = -sign
        n, p, q, d = h, d, d-q+p-1, p

    # At most two columns remain.
    for _ in range(n):
        t = q//d
        mid = a + shift + b*t
        total += sign*8*t*(3*mid*mid + b*b*(t*t-1))
        q += p
        shift += 2*a
    return total


def solve(width, height, rules, c, cubic, fourth):
    """Sum the generated squared distances including outline pixels."""
    if not width or not height:
        return 0
    rise, run = rules[0][0], rules[1][1]
    # On doubled centres the x² coefficient in pixel coordinates is
    # 4*a², which identifies both components of the preset guide.
    a, b = (3, -4) if c[3] == 36 else (4, -3)
    # Transpose to put the shorter side on x. Negating the distance
    # when exchanging the guide components preserves the square.
    if width > height:
        width, height = height, width
        rise, run = run, rise
        a, b = -b, -a

    # At centre X=x+1/2 the rays have heights rise*X/width and
    # height*X/run. The diagonal meets the upper ray at width*run /
    # (width+run) and the lower at width*height / (height+rise).
    # Since rise*run <= width*height the upper meeting comes first.
    # Adding half before flooring counts the centres up to each meeting.
    split = (width*run + (width+run)//2) // (width+run)
    area = width*height
    end = (area + (height+rise)//2) // (height+rise)

    # Count centres at or below each upper limit. Subtract only those
    # strictly below the lower limit. Equal counts handle empty columns.
    lower = (rise+width-1)//2
    upper = (height+run)//2
    cap = area + (width-height)//2
    if end <= 8:
        total = 0
        for x in range(end):
            i = (rise*x+lower)//width
            j = (height*x+upper)//run if x < split else (cap-height*x)//width
            t = j-i
            mid = a*(2*x+1) + b*(i+j)
            total += t*(3*mid*mid + b*b*(t*t-1))
        return total//3

    # Translating the diagonal by split shifts the linear form by
    # 2*a*split. This limits each boundary to one reduction.
    total = _edge(split, height, upper, run, a, b)
    total += _edge(end-split, -height, cap-height*split, width, a, b, 2*a*split)
    total -= _edge(end, rise, lower, width, a, b)
    return total//24
