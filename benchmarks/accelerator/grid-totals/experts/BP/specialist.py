"""Exploit central symmetry in the token realignment search.

Let W,H be the largest offsets and X=2x-W, Y=2y-H. Use progress
R=X+Y and drift G=X-Y as coordinates. The twelve constraints come
in reflected pairs. The odd part of the cost therefore sums to zero.
Even after rounding the limits, five pairs reduce to

    |R| <= J(G) = min(p, a-2|G|, b-6|G|).

The sixth is |e*R+h*G| <= limit, with h > 6e > 0 after choosing
the sign of G. Only this last direction can need a floor callback.
"""


def _piece(n, g, t, slope, sign, A, B, C, D):
    """Sum F on G=g+z, T=t+slope*z+sign*(-1)^i, z=2i-(n-1)."""
    if n == 1:
        t += sign
        return t*(A + B*g*g + t*(C*g + D*t))
    # On the unrounded line the odd moments of z vanish. Keep the
    # constant and quadratic terms of F, with sum(z²)=n*(n²-1)/3.
    a, c, d = A+B*g*g, C*g, D*t
    p, q = B+C*slope, C+3*D*slope
    v = p+q*slope
    square = n*n-1
    total = n*t*(a+t*(c+d)) + n*square//3 * ((B+p)*slope*g + v*t)
    if sign:
        # Translating T by +/-1 adds C*G+3*D*T and an alternating
        # quadratic. The alternating sums of 1,z,z² are (1,0,n²-1)
        # for odd n and (0,-n,0) for even n.
        total += n*(c + 3*d)
        if n & 1:
            total += sign*(a + (2*c+3*d)*t + D + v*square)
        else:
            total -= sign*2*n*(p*g + q*t)
    return total


def _tilted(n, g, t, u, rem, e, cubic, A, B, C, D):
    # G=g+2i, T=t+2i+4z where z=floor((rem-u*i)/e).
    # Each increment of z is q or q+1. An extreme final value means
    # every increment was the same, so moments suffice once more.
    q, r = divmod(-u, e)
    k = n-1
    residue = r*k + rem
    if residue < e or residue >= e*k:
        slope = 1 + 2*q if residue < e else 3 + 2*q
        return _piece(n, g+k, t+slope*k, slope, 0, A, B, C, D)

    # Expand the quadratic F/T in (1,i,z,i²,iz,z²), then multiply by T.
    f = A + B*g*g + t*(C*g + D*t)
    i = 4*B*g + 2*C*(g+t) + 4*D*t
    z = 4*C*g + 8*D*t
    ii, iz, zz = 4*(B+C+D), 8*(C+2*D), 16*D
    weights = (t*f, t*i+2*f, t*z+4*f, t*ii+2*i,
               t*iz+2*z+4*i, t*zz+4*z, 2*ii,
               4*ii+2*iz, 4*iz+2*zz, 4*zz)
    return cubic(n, -u, rem, e, weights)


def _tiny(W, H, p, a, b, e, h, limit, setup, left, right):
    # Context eight implies p<=11 and a<=12. Since 4X = R+(R+2G)
    # and 4Y = R+(R-2G), at most six values of each parity are possible.
    total = 0
    for X in range(-4-(W&1), 6, 2):
        if abs(X) > W:
            continue
        x = (X+W)//2
        for Y in range(-4-(H&1), 6, 2):
            if abs(Y) > H:
                continue
            R, G = X+Y, X-Y
            if (abs(R) <= min(p, a-2*abs(G), b-6*abs(G))
                    and abs(e*R+h*G) <= limit):
                y = (Y+H)//2
                total += (x+1)*(y+1)*(setup+left*x+right*y)
    return total


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    W, H = width-1, height-1
    setup, left, right = c[0], c[7], c[8]
    # Extract the actual doubled bounds after the generator's floors.
    # Swapping X and Y changes the centers of each matched pair by
    # an even integer, so their rounded centered bounds still agree.
    p = 2*rules[2][2] - W - H
    a = 2*rules[4][2] - 3*W + H
    b = 2*rules[8][2] - 7*W + 5*H
    u, neg_v, cap = rules[0]
    v = -neg_v
    if u < v:
        W, H, u, v = H, W, v, u
        left, right = right, left
        cap = rules[1][2]
    e, h = u-v, u+v  # odd gain, even scale, so e never vanishes
    limit = 2*(2*cap - u*W + v*H)
    if min(width, height) < 8:
        return _tiny(W, H, p, a, b, e, h, limit, setup, left, right)

    # For the shorter length N >= 8 the radii satisfy p <= 1.45N
    # and a <= sqrt(1.45²+0.90²)N. Thus (p+a)/4 < 0.8N <= N-1
    # and the grid cannot clip the polygon. A real slice exists iff J>=0 and
    # h*|G| <= limit+e*J. The lattice requires G congruent to W-H mod 2.
    radius = min(a//2, b//6, (limit+e*p)//h,
                 (limit+e*a)//(h+2*e), (limit+e*b)//(h+6*e))
    radius -= (radius-W+H) & 1
    if radius < 0:
        return 0

    # The even part of the score times 32 is
    # Q=4mnK + (j+k+l)R² + 2(j-k)RG + (j+k-l)G².
    m, n = W+2, H+2
    K = 2*setup + left*W + right*H
    j, k, l = n*left, m*right, K + m*left + n*right
    D = j+k+l
    A, B, C = 12*m*n*K-4*D, 3*(j+k-l), 3*(j-k)
    # For fixed G, R advances by four. F(G,T)=T(A+BG²+CGT+DT²)
    # satisfies F(G,R+2)-F(G,R-2)=12Q. The lower endpoint at -G
    # is the reflection of the upper endpoint at G and F is odd
    # under that reflection. Sum only upper endpoints and divide by
    # 32*12/2. Empty integer slices have cancelling endpoints.

    # The steep tilted edge takes over once it lies below all five
    # ordinary lines. The gain range gives h > 127e, while b < 3.1N
    # and limit >= h*floor(0.35N)-4. Thus limit > e*b. Each pair of
    # opposite slopes crosses the tilted line later on its falling side.
    cut = min(radius, max((limit-e*p)//h, (limit-e*a)//(h-2*e),
                          (limit-e*b)//(h-6*e)))
    inner, outer = (a-p)//2, (b-a)//4
    if inner > outer:
        inner = outer = (b-p)//6
    first = -radius
    total = 0
    for stop, slope, intercept in ((-outer-1, 6, b), (-inner-1, 2, a),
                                   (inner, 0, p), (outer, -2, a),
                                   (radius, -6, b)):
        if first > cut:
            break
        last = min(stop, cut)
        if first > last:
            continue
        # R = G-2H mod 4. All five intercepts have the same parity
        # as G and all slopes are even. The correction to the real
        # bound alternates between 0 and 2 as G advances by two.
        count = (last-first)//2 + 1
        g = first + count-1
        sign = 1 - ((intercept+(slope-1)*first+2*H) & 3)
        t = intercept+slope*g+1
        total += _piece(count, g, t, slope, sign, A, B, C, D)
        first += 2*count
    if first <= radius:
        # On this edge y is bounded by u*(x-y)+e*y <= cap.
        delta = (first+W-H)//2
        y0, rem = divmod(cap-u*delta, e)
        t = first + 4*y0 - 2*H + 2
        count = (radius-first)//2 + 1
        total += _tilted(count, first, t, u, rem, e, cubic, A, B, C, D)
    return total//192
