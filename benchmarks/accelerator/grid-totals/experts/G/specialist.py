"""Contrast coordinates for the five brightness taps.

Let X,Y be errors from the reference pair and k=Y-X. Every tap has
weights summing to T=2**21, so its test becomes |T*X + v*k| <= m.
Let h(k) be the smallest floor((m-v*k)/T) over the taps. It bounds X
above and reflection gives the lower endpoint -h(-k). Pairing opposite
errors cancels the odd-degree terms. A quartic sum is needed only when
the two ends of the short code range clip the pair differently.
"""


def _flat(cap, sign, left, stop, z, light):
    """Sum one side at a constant cap over left <= k < stop."""
    if not cap or stop == left:
        return 0
    # p=k+sign*z. The side contributes cap*p²*(light-z+sign*(cap+1+p)).
    a, b = left+sign*z, stop-1+sign*z
    n = stop-left
    squares = n*a*b + n*(n-1)*(2*n-1)//6
    cubes = n*(a+b)*(a*(a-1)+b*(b+1))//4
    return cap*((light-z+sign*(cap+1))*squares + sign*cubes)


def _single(left, stop, v, m, sign, z, light, fourth):
    """Sum the side that still follows a tap when the other is clipped."""
    # A narrow grid can leave only one or two distinct tap heights
    # between the clips. Locate their switch with one integer division.
    start_height = (m-v*left) >> 21
    end_height = (m-v*(stop-1)) >> 21
    if start_height == end_height:
        return _flat(start_height, sign, left, stop, z, light)
    if start_height == end_height+1:
        mid = (m-(start_height << 21))//v + 1
        return (_flat(start_height, sign, left, mid, z, light)
                + _flat(end_height, sign, mid, stop, z, light))
    # After k=left+i the charge is (p+i)^2*t*(q+sign*(i+t)).
    p = left+sign*z
    q = light+sign*(left+1)
    terms = (0, 0, p*p*q, 0, p*(2*q+sign*p), sign*p*p, 0,
             q+2*sign*p, 2*sign*p, 0, 0, sign, sign, 0, 0)
    return fourth(stop-left, -v, m-v*left, 1 << 21, terms)


def solve(width, height, rules, c, cubic, fourth):
    """Sum the score for the generated brightness test."""
    if not width or not height:
        return 0

    # Recover reference contrast z, the allowed error radius and xref
    # from the contrast limits and the midpoint of the first tap.
    rise, fall = rules[10][2], rules[11][2]
    z = (rise-fall)//2
    radius = rise-z
    centre = (rules[0][2]-rules[1][2])//2
    ref = (centre-rules[0][1]*z) >> 21
    light = 2*ref + z + c[3]

    # Exchange texels to make W=width-1 the shorter range. The last
    # tap then puts at most 1/8 weight on X. Thus for H=height-1,
    # |Y| <= .32*H + radius/8 <= .38*H. Both grid limits for Y allow
    # at least floor(.45*H), so those limits can be omitted.
    if width > height:
        width, height, ref, z = height, width, ref+z, -z
        order, col = range(8, -1, -2), 0
    else:
        order, col = range(0, 10, 2), 1

    # For fixed k, the score is (z+k)^2*(light+k+2*X).
    # Start with its X=0 term for every k. Signed sums on either side
    # correct this even when the feasible interval misses the origin.
    size = 2*radius+1
    constant = light*z*z
    square = light+2*z
    total = size*constant + (size*radius*(radius+1)//3)*square
    # With W=0 all permitted k pass at X=0. With radius zero, k=0
    # and every margin is below T, forcing X=Y=0.
    if width == 1 or not radius:
        return total

    # No extra projection search is needed. Let f be the tolerance
    # fraction and k>=0. Put r=min(k,f*W). Since k<=f*(W+H) and each
    # unrounded margin is at least both u*f*W and v*f*H, h(k)>=-ceil(r)
    # and h(-k)>=floor(r). The grid caps allow floor(r). Thus the
    # integer endpoints are ordered or one step apart with zero count.
    # Negative k exchanges the two sides. Flooring the margins preserves
    # every integer inequality.
    chain = []
    for index in order:
        v = rules[index][col]
        m = (rules[index][2]+rules[index+1][2])//2
        # Tap weights v increase. The new line can replace only a suffix
        # of the running minimum. Keep the earlier tap at an exact tie.
        left = -radius
        while chain:
            start, old_v, old_m = chain[-1]
            cross = (m-old_m)//(v-old_v)+1
            if cross > start:
                left = cross
                break
            chain.pop()
        if left <= radius:
            chain.append((left, v, m))

    # h decreases. Each horizontal cap truncates just an initial segment.
    # The two cuts delimit the part where only one tap sum is required.
    pos, neg = width-1-ref, ref
    first = paired = -radius
    sign = 1
    _, v, m = chain[0]
    if ((m+v*radius) >> 21) > min(pos, neg):
        plus = minus = radius+1
        for _, v, m in chain:
            plus = min(plus, (m-((pos+1) << 21))//v+1)
            minus = min(minus, (m-((neg+1) << 21))//v+1)
        plus, minus = max(-radius, plus), max(-radius, minus)
        total += _flat(pos, 1, -radius, plus, z, light)
        total += _flat(neg, -1, -radius, minus, z, light)
        if plus < minus:
            first, paired = plus, minus
        else:
            first, paired, sign = minus, plus, -1

    # For sign s=+1 or -1 the sum at X=s,2s,...,s*t and contrast
    # error s*k is (z+s*k)^2*t*(light+s*(k+1+t)). With common t=h(k)
    # the two signs reduce to t*(A+C*k²+F*k*(t+1)).
    A, C, F = 2*constant, 2*square, 4*z
    stop = radius+1
    for left, v, m in reversed(chain):
        if stop <= first:
            break
        if left < first:
            left = first
        start = left
        if left < paired:
            start = min(stop, paired)
            total += _single(left, start, v, m, sign, z, light, fourth)
        n = stop-start
        if n <= 4:
            for k in range(start, stop):
                t = (m-v*k) >> 21
                total += t*(A+k*(C*k+F*(t+1)))
        else:
            weights = (0, 0, A+start*(C*start+F), 0, 2*C*start+F,
                       F*start, 0, C, F, 0)
            total += cubic(n, -v, m-v*start, 1 << 21, weights)
        stop = left
    return total
