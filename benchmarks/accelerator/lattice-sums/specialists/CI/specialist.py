"""Sum the dispenser's two cumulative dose ramps in one Euclidean descent.

A gate spans less than a second. Its two counts are equal or differ by
one, so the captured amount is F(closing) - F(opening), with
F(y) = first*y + gain*y*(y-1)/2. This includes the closing endpoint.

Both lines have the same slope. At each reduction we sum twice the
answer using P(x,y) = (A + 2*B*x + D*y)*y for the opening line and
P(x,y) + 2*delta*y for the closing line. Only A differs between them.
The top edges cancel in degree two. The remaining strips share one
denominator reduction and at most one unmatched strip. Each descent
at least halves the denominator and uses constant working storage.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    stride, b0, d = left
    b1 = right[1]
    first, gain = yes[0], yes[2]
    if n == 1:
        return first if b1 >= d else 0

    # The opening phase starts in [0,d) and stride is 1.28 to 1.32
    # seconds. Advance the next dose once, plus once more on carry.
    a = stride - d
    if n == 2:
        # After a carry the phase is below 0.32 seconds. Even the
        # longest opening then ends before the next whole second.
        answer = first if b1 >= d else 0
        return answer + first + gain if b0+a < d <= b1+a else answer
    if n <= 16:
        threshold = d - (b1-b0)
        answer = 0
        for _ in range(n):
            if b0 >= threshold:
                answer += first
            first += gain
            b0 += a
            if b0 >= d:
                b0 -= d
                first += gain
        return answer

    # y_i = u*x + v_i + floor((a*x+b_i)/d), with 0 <= a <= d/2.
    # W = B + u*D is half the mixed coefficient after shearing by u.
    u, v0, v1 = 1, 0, 0
    if b1 >= d:
        b1 -= d
        v1 = 1
    A, delta = 2*first-gain, 0
    D = W = gain
    answer = 0
    while True:
        last = n-1
        h, rem = divmod(a*last, d)
        gap = d-rem
        extra0, extra1 = b0 >= gap, b1 >= gap
        r0 = v0+h+extra0
        r1 = v1+h+extra1

        # Subtract the two straight upper edges y_i = u*x + r_i.
        if r1 != r0:
            answer += n*(r1-r0)*(A+D*(r1+r0)+W*last)
        if delta:
            answer += n*delta*(2*r1+u*last)

        # Strip z is missing from the first L_i(z) columns, where
        # L_i(z) = ceil((d*(z+1)-b_i)/a). The opening increment is
        # A + D*(2*v0+2*z+1) + 2*W*x. Its negative sum over x < L
        # has the same form in (z,L), with new B = -D and new D = -W.
        A = W-A-D*(2*v0+1)
        delta = D*(v0-v1)-delta
        if extra0 != extra1:
            # At z = h only one line has this strip. Count backwards
            # from the last column to its first crossing.
            if extra1:
                m = last - (b1-gap)//a
                answer += m*(A+2*delta-2*D*h-W*m)
            else:
                m = last - (b0-gap)//a
                answer -= m*(A-2*D*h-W*m)
        elif extra0:
            h += 1
        if not h:
            return answer//2

        shift = d+a-1
        if h <= 2:
            # Charge the remaining common strips at z = 0 and possibly 1.
            m0 = (shift-b0)//a
            m1 = (shift-b1)//a
            answer += (m1-m0)*(A-W*(m1+m0)) + 2*delta*m1
            if h == 2:
                shift += d
                m0 = (shift-b0)//a
                m1 = (shift-b1)//a
                answer += (m1-m0)*(A-2*D-W*(m1+m0)) + 2*delta*m1
            return answer//2

        n = h
        v0, b0 = divmod(shift-b0, a)
        v1, b1 = divmod(shift-b1, a)
        u, rem = divmod(d, a)
        d = a
        if 2*rem > d:
            # Reflect both levels via -floor(t/d) = floor((d-1-t)/d).
            # This negates the terms odd in the level. The residual
            # slope is at most half the divisor for the next descent.
            u, a = -u-1, d-rem
            v0, v1 = -v0, -v1
            b0, b1 = d-1-b0, d-1-b1
            A, delta = -A, -delta
            D, W = -W, D-u*W
        else:
            a = rem
            D, W = -W, -D-u*W
