"""Dense image transforms with complementary projection constraints.

Use the positive sizes W and H. The bound (113*pane-15)//112 on
either size fits the smaller catalog dimension since the pane takes
at most 90 percent of that side. A pane clamped to two allows only
size one. The remaining tests and the work W*H*(W+H) are symmetric.
Use three times the work per plane, so a reflected pair costs six
times the work of its representative.
"""


def _square(n):
    # Three times the work on the square 1..n by separability.
    pairs = n*(n+1)//2
    return 2*pairs*pairs*(2*n+1)


def _diagonals(n):
    # Six times the work over all positive pairs with W+H <= n.
    # The diagonal of sum s contributes s**2 * (s**2-1).
    t = n*(n+1)
    return t*(t-2)*(2*n+1)//10


def _fringe(lo, stop, limit, a, b):
    # Signed sum of 6*W*H*(W+H) through H=(limit-a*W)//b.
    # Used only for short runs or rounding an endpoint by <= 7 pixels.
    sign = 1
    if lo > stop:
        lo, stop, sign = stop, lo, -1
    total = 0
    for w in range(lo, stop):
        h = (limit-a*w)//b
        total += w*h*(h+1)*(3*w+2*h+1)
    return sign*total


def _steep(lo, hi, limit, a, b):
    # The two outer normals satisfy 2*a = b*b-1, b in {5,15}.
    # Use that identity to sum full periods with no floor recurrence.
    stop = hi+1
    if stop <= lo:
        return 0
    if stop-lo <= 16:
        return _fringe(lo, stop, limit, a, b)

    # Pick centers w with (limit-a*w) mod b = floor(k/2), k=b//2.
    # Since -2*a is 1 modulo b this fixes the phase directly.
    # For -k <= i <= k the corresponding height at w+i is exactly
    # h - ceil(b*i/2). Each subsequent center adds b to w and -a to h.
    k = b//2
    phase = 2*(k//2-limit)
    first = lo+(phase-lo)%b
    after = stop+(phase-stop)%b
    n = (after-first)//b
    result = (_fringe(lo, first-k, limit, a, b)
              + _fringe(after-k, stop, limit, a, b))

    # In a block let U=2*W, V=2*H+1, so 16 times a scaled column
    # is P(U,V)=U*(3*U+2*V)*(V*V-1). The offsets i=-k..k in a block
    # change (U,V) by (2*i,-b*i-(i%2)). Define the block polynomial
    # B(x,y) = sum_i P(x+2*i, y-b*i-(i%2)).
    #
    # Center the n successive blocks together. Their centers are
    # (x+b*j, y-a*j) for j=1-n,3-n,...,n-1. Odd powers of j cancel.
    # The fixed expansions below are the coefficients of 1,j^2,j^4
    # in B(x+b*j,y-a*j) for the two possible normals. Equivalently
    # the second coefficient is half the second directional derivative
    # of B along (b,-a), and the last is b^2*(3*b-2*a)*a^2.
    x = 2*first+b*(n-1)
    y = 2*((limit-a*first)//b)+1-a*(n-1)
    xx, yy = x*x, y*y
    if b == 5:  # (12,5)
        base = (xx*(15*yy-12*y+741) + x*(y*(10*yy-12*y+302)-60)
                - 480*yy + 192*y - 6816)
        second = x*(2160*x+720*y-288) - 1425*yy + 1140*y - 68715
        order4 = -32400
    else:  # (112,15)
        base = (xx*(45*yy-48*y+188979) + x*(y*(30*yy-48*y+277218)-166320)
                - 47040*yy + 56448*y - 101016384)
        second = (x*(564480*x+826560*y-440832)
                  - 141075*yy + 150480*y - 1013275725)
        order4 = -505209600
    # The mean j^2 is (n^2-1)/3, and the mean j^4 is (3*n^2-7)/5
    # times the mean j^2. Each fourth coefficient is divisible by five.
    nn = n*n
    second += (3*nn-7)*(order4//5)
    return result + n*(3*base+(nn-1)*second)//48


def _center(n, u, v, bound, fourth):
    # Both dimensions <= n. On diagonal s=W+H both dimensions must
    # also be <= floor((bound-v*s)/(u-v)). This smaller divisor handles
    # both central angles with one call. A fractional tip can be empty.
    last = (2*bound)//(u+v)
    if last >= 2*n:
        return _square(n)
    split = (bound-(u-v)*n)//v
    # Through s=n every pair fits. Above it take twice the prefix up
    # to the dimension cap and remove the full diagonal once. This
    # cancels exactly even when the cap is floor(s/2) on an odd s.
    # For s=n+1..split the cap is n and the prefix sum telescopes.
    result = _diagonals(n) - _diagonals(last)//2
    result += n*(n+1)*split*(split+1)*(split-n)
    lo = split+1
    if last-split <= 12:
        for s in range(lo, last+1):
            t = (bound-v*s)//(u-v)
            result += s*t*(t+1)*(3*s-2*t-1)
        return result
    # Sum s*t*(t+1)*(3*s-2*t-1) with s=lo+i in one rounded call.
    k = 3*lo
    weights = (0, 0, lo*(k-1), 0, 2*k-1, lo*(k-3),
               0, 3, 2*k-3, -2*lo, 0, 0, 3, -2, 0)
    return result + fourth(last-split, -v, bound-v*lo, u-v, weights)


def solve(width, height, rules, c, cubic, fourth):
    """Use the projection order, integer pane sizes and per-plane cost."""
    if not width or not height:
        return 0
    far = rules[0][2]+127              # 113*pane
    middle = rules[1][2]+17           # 13*pane
    u, v, offset = rules[2]
    inner = offset+u+v
    near = 126-rules[6][2]            # 113*minimum - 1

    # For W >= H the three upper lines have normals (u,v), (12,5),
    # (112,15) in that order as W grows. The generator's angle range
    # ensures u > v and both crossings are on this half of the boundary.
    # The last usable W requires H >= 1 and 15*W+112*H >= near+1.
    center = (v*middle-5*inner)//(12*v-5*u)
    bend = (far-3*middle)//76
    end = min((far-15)//112, (112*far-15*(near+1))//(112**2-15**2))

    # First apply the upper bounds. Beyond the center square exactly
    # one dimension is larger than center, so double these strips.
    total = _center(center, u, v, inner, fourth)
    total += _steep(center+1, bend, middle, 12, 5)
    total += _steep(bend+1, end, far, 112, 15)

    # Failure of the minimum span means 15*W+112*H <= near or its
    # reflection. The smaller dimension is at most low. All such
    # failures inside the end square satisfy the upper tests. When
    # low is positive, 4*minimum <= pane. Hence low is less than the
    # height 5*pane/19 at the outer bend. Past that bend the definition
    # of end keeps the near boundary below the far one.
    low = near//127
    if low:
        # Count horizontal strips and their reflections. Their overlap
        # is the low square, so restore it once. The first full strips
        # are capped by end. The rest have the same slope as the far edge.
        full = max(0, (near-15*end)//112)
        total += _square(low) - full*(full+1)*end*(end+1)*(full+end+1)
        total -= _steep(full+1, low, near, 112, 15)
    return c[7]*(total//3)
