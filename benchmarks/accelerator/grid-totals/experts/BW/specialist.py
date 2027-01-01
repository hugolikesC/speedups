"""Sum the proof costs using central symmetry about the catalogue target.

Subtract the integer target from both counts. Each pair of rules then
bounds the absolute value of one linear form. Keep the shorter catalogue
axis horizontal. The two blue-biased strips imply 6*abs(y) <= B+D,
which is at most 2.024 times the longer span. Thus even the shorter
half of the vertical range suffices for every integer y. The horizontal
range may have one extra column at original count zero. Price it separately.

On the symmetric remainder the linear and cubic terms in the translated
cost cancel. The lower edge at x is the negative of the upper edge at -x.
Only one envelope and a quadratic cost remain. Its discrete primitive is
cubic, so the quartic callback is unnecessary.
"""


def _prefix(n, stamp, blue):
    # For zero amber rings the cost at y is
    # (y+1)*stamp + blue*y*(y+1)*(y+2). Sum for 0 <= y < n.
    return n*(n+1)*(2*stamp + blue*(n-1)*(n+2))//4


def _top(x, a, f, b, h, m, t, g, d):
    return min(a-3*x, f+3*x, (b-x)//3, (h+x)//3, (m-g*x)//d, (t+g*x)//d)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    # Total and difference can have different tolerances. Recover both
    # from opposite pairs, preserving the calibrated gain exactly.
    # (a,f), (b,h) and (m,t) refer to amber, blue and neutral light.
    a = (rules[0][2]+rules[1][2])//2
    f = (rules[2][2]+rules[3][2])//2
    b = (rules[4][2]+rules[5][2])//2
    h = (rules[6][2]+rules[7][2])//2
    m = (rules[8][2]+rules[9][2])//2
    t = (rules[10][2]+rules[11][2])//2
    g, d, _ = rules[8]
    stamp, amber, blue = c[0], c[6], c[9]
    if width > height:
        # Exchanging the two counts and their pass rates preserves cost.
        width, height = height, width
        a, f, b, h = b, h, a, f
        g, d = d, g
        amber, blue = blue, amber

    X, Y = width//2, height//2
    extra = 0
    if width == 2*X and 6*X <= a+f:
        first = Y-_top(X, a, f, b, h, m, t, g, d)
        stop = Y+1+_top(-X, a, f, b, h, m, t, g, d)
        if first < stop:
            extra = _prefix(stop, stamp, blue)-_prefix(first, stamp, blue)

    # Let W and H be the two spans with W <= H. The amber pair gives
    # 6*abs(x) <= a+f, hence abs(x) <= .253*(W+H/3). This cut is exact.
    # Starting at y=0, move just enough to satisfy the tighter amber
    # condition. This takes at most floor(abs(a-f)/2) steps, bounded
    # by .006*(3W+H) <= .024H even after rounding the tolerances.
    # Then abs(x)+3*abs(y) <= .410H < .247*(W+3H) for positive H.
    # With r=g/d <= 1.016, the neutral margin .222*(rW+H) exceeds
    # r*.253*(W+H/3)+.024H. All the tested projections are integers.
    radius = min((width-1)//2, (a+f)//6)

    # Even part in offsets x,y is K + 3P*x² + 6Q*x*y + 3S*y².
    size = X+Y+1
    K = size*(stamp+blue*(size*size-1))
    K += (amber-blue)*X*(X+1)*(X+2+3*Y)
    P, S = amber*size, blue*size
    Q = amber*X + blue*Y + (amber+blue)//2

    # Reflect the negative rows and count the middle row once. For
    # upper level z, the column polynomial after combining both halves
    # is (2z+1)*(K+3P*x²+S*z*(z+1)) + 6Q*x*z*(z+1).
    if radius <= 2:
        for x in range(-radius, radius+1):
            z = _top(x, a, f, b, h, m, t, g, d)
            extra += (2*z+1)*(K+3*P*x*x+S*z*(z+1)) + 6*Q*x*z*(z+1)
        return extra

    # Slopes are already decreasing. Retain only lines that win at
    # integer columns. Give an exact intersection to the previous line.
    hull = []
    for u, v, w in ((3, f, 1), (g, t, d), (1, h, 3),
                    (-1, b, 3), (-g, m, d), (-3, a, 1)):
        while hull:
            start, i, j, k = hull[-1]
            cut = (v*k-j*w)//(i*w-u*k) + 1
            if cut > start:
                break
            hull.pop()
        else:
            cut = -radius
        if cut <= radius:
            hull.append((cut, u, v, w))

    hi = radius
    scaled = 0
    while hull:
        lo, u, v, w = hull.pop()
        n = hi-lo+1
        if n <= 2:
            for x in range(lo, hi+1):
                z = (u*x+v)//w
                extra += (2*z+1)*(K+3*P*x*x+S*z*(z+1)) + 6*Q*x*z*(z+1)
            hi = lo-1
            continue
        if w == d:
            # The calibrated line has slope close to +1 or -1. If the
            # residual has equal endpoint floors it is constant throughout.
            slope = 1 if u > 0 else -1
            rem = u-slope*d
            intercept = (rem*lo+v)//d
            if (rem*hi+v)//d != intercept:
                # Translate x by lo to price this edge in a single call.
                base = K+3*P*lo*lo
                linear = 6*P*lo
                cross = 6*Q*lo
                weights = (base, linear, 2*base+S+cross, 3*P,
                           2*linear+6*Q, 3*S+cross, 0, 6*P, 6*Q, 2*S)
                extra += cubic(n, u, u*lo+v, d, weights)
                hi = lo-1
                continue
            u, v, w = slope, intercept, 1

        # For denominator 1 or 3 each residue class is a straight line.
        # Write 2x=A+w*j and 2z+1=B+u*j where j=2i-(length-1).
        # Its odd moments vanish. Its mean square is (length²-1)/3.
        # The formula below accumulates four times the column sum.
        alpha = P*w*w + 2*Q*w*u + S*u*u
        beta = 2*P*w*u + Q*u*u
        if w == 1:
            A = lo+hi
            B = u*A+2*v+1
            middle = B*(4*K+3*P*A*A) + (3*Q*A+S*B)*(B*B-1)
            scaled += n*(middle+(n*n-1)*(alpha*B+beta*A))
        else:
            for x in (lo, lo+1, lo+2):
                last = (hi-x)//3
                A = 2*x+3*last
                B = 2*((u*x+v)//3)+1+u*last
                middle = B*(4*K+3*P*A*A) + (3*Q*A+S*B)*(B*B-1)
                scaled += (last+1)*(middle+last*(last+2)*(alpha*B+beta*A))
        hi = lo-1
    return extra + scaled//4
