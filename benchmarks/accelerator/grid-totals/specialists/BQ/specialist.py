"""Sum the three linear ramps over the closed triangle of texel centres.

When both sides have at least two texels, the vertices (0,0), (width,p)
and (q,height) cut three disjoint right triangles from the array. Each
corner excludes its diagonal so that all edge ties stay in the tile.
Central reflection accounts for the even terms of the weight. The odd
terms need only a six-coefficient Euclidean reduction.
"""


def _cut(m, n, X, Y, bias, a, d, sign):
    """2880 times the excluded weight below the open diagonal.

    Local centred coordinates s=2*i+1-m, t=2*j+1-n satisfy m*t < n*s.
    Eight times the weight is (X+s)(Y+sign*t)(K+a*s+sign*d*t).
    The third corner reverses the row order. The other two use positive
    signs, exchanging x and y for the left edge.

    The scale combines 8 for the coordinates, 24 for a primitive of
    the odd cubic, and 15 for fourth moments. Each new width is at
    most half the old one, so the work is logarithmic in the shorter
    leg with constant storage.
    """
    K = bias + a*X + d*Y
    m2, n2 = m*m, n*n
    # Even part with half weight on the diagonal is half the rectangle.
    center = X*Y*K
    total = 60*m*n*(3*center + a*Y*(m2-1) + d*X*(n2-1))
    m0, n0 = m, n

    # Odd part L*s + M*t + A*s^3 + B*s^2*t + C*s*t^2 + D*t^3.
    # Exchanging axes complements the triangle. Its odd rectangle sum
    # is zero, so transpose and negate to start with a steep slope.
    L, M = Y*(K+a*X), sign*X*(K+d*Y)
    B, C = sign*a, d
    if m > n:
        m, n, m2, n2 = n, m, n2, m2
        L, M, B, C = -M, -L, -C, -B
    A = D = 0
    ex = ey = 0
    while m > 1:
        # Shear t -> z=t-k*s. Each lattice axis either has midpoint
        # samples (flag 0) or both endpoints at half weight (flag 1).
        # Only an odd k with midpoint x samples toggles the y offset.
        k, r = divmod(n, m)
        if 2*r > m:
            k += 1
            r -= m
        ez = ey ^ (k & (1-ex))
        r2 = r*r
        kd = k*D
        B1 = B+k*(2*C+3*kd)

        # A scaled primitive P(s,t) of the odd cost satisfies
        # P(s,t+1)-P(s,t-1) = 24*cost(s,t), P(s,0)=0.
        # Its coefficients of t, t^2, t^3, t^4 respectively are
        # s*(12*L-4*C+12*A*s*s), 6*(M-D+B*s*s), 4*C*s and 3*D.
        # Translating a cut by k*s adds P(s,k*s) to the primitive
        # of the sheared cost. The new lower cut is -abs(r) in that
        # primitive. Subtract the original lower cut at -n.
        #
        # At a tie average the two neighbouring cuts. A lower cut
        # through an endpoint likewise uses (-n-1,-n+1), with mean
        # square n2=n*n+ey and fourth moment n2*n2+4*ey*n*n.
        # x2 and x4 are 3 and 15 times the mean of s^2 and s^4.
        if ex:
            x2 = m2+2
            x4 = m2*(3*m2+20)-8
        else:
            x2 = m2-1
            x4 = x2*(3*m2-7)
        z2 = r2+ez
        p2 = k*(12*L-4*C+6*k*(M-D)) + 6*(B1*z2-B*n2)
        p4 = k*(12*A+k*(6*B+k*(4*C+3*kd)))
        p0 = (2*M+D*(z2+n2-2))*(z2-n2)
        if D and (ez or ey):
            p0 += 4*D*((r2 if ez else 0)-(n2-1 if ey else 0))
        total += m*(45*p0 + 5*x2*p2 + x4*p4)
        if not r:
            break

        # Substitute t=z+k*s. When r<0, also reflect s -> -s
        # before exchanging axes. The lattice cannot contain corners
        # since the shear and exchange preserve nonzero parity pairs.
        L1, A1, C1 = L+k*M, A+k*(B+k*(C+kd)), C+3*kd
        if r < 0:
            L, M, A, B, C, D = -M, L1, -D, C1, -B1, A1
            r = -r
        else:
            L, M, A, B, C, D = -M, -L1, -D, -C1, -B1, -A1
        m, n, m2, n2, ex, ey = r, m, r2, m2+ex, ez, ex
    else:
        # Unit width. At s=-1 nothing remains and at s=1 the entire
        # column has half weight. For midpoint sampling only s=0
        # remains and the primitive needs just its even powers of t.
        if ex:
            return total + 60*n*(3*(L+A)+(n2-1)*C)
        ez = ey ^ (n & 1)
        total -= 45*((2*M+D*(n2+ez-2))*(n2-ez) + (4*D*(n2-1) if ey else 0))
        return total - 180*center if ez else total

    # Here m is the gcd. An endpoint lattice on the final horizontal
    # cut means there were m tied centres. Their original coordinates
    # are (s,t) = (u,v)*(2*i+1-m) for i in range(m). The odd terms
    # cancel, so remove half the constant and quadratic weights.
    if ez:
        total -= 180*m*center
        u, v = m0//m, n0//m
        bend = a*Y*u*u + sign*(K+a*X+d*Y)*u*v + d*X*v*v
        total -= 60*m*(m*m-1)*bend
    return total


def solve(width, height, rules, c, cubic, fourth):
    """Use the triangle vertices and factored weights from the generator."""
    if not width or not height:
        return 0
    p, q = rules[0][0], rules[1][1]
    base, a, d = c[0], c[7], c[8]
    if width > height:
        width, height, p, q, a, d = height, width, q, p, d, a

    # A one-texel axis is centred at 1 on a drawing of width 2.
    if width == 1:
        low = p//2
        return (height*(height+1)*(3*base+2*d*(height-1))
                - low*(low+1)*(3*base+2*d*(low-1)))//6

    u, v = height-p, width-q
    if width <= 12:
        # For a few columns integrate the y ramp directly. Boundaries
        # include the diagonal, so round ties down below and up above.
        # The column prefix at t, scaled by 6, is (x+1)*t*(t+1)*(b+d*t)
        # after the rescaling below. Factor out the difference of cuts.
        lower = (width+p-1)//2
        left, right = (height+q)//2, rules[2][2]+v
        d *= 2
        a *= 3
        b = 3*base-d
        total = 0
        for x in range(width):
            low = (p*x+lower)//width
            high = (height*x+left)//q if x < q else (right-u*x)//v
            s = high+low
            total += (x+1)*(high-low)*((s+1)*(b+d*s)-d*high*low)
            b += a
        return total//6

    # Use x+1 and y+1 for both the area sum and the three cuts.
    # Shifting both ramps by one moves the constant term to bias/2.
    bias = 2*(base-a-d)
    total = (240*width*(width+1)*height*(height+1)
             * (3*base+2*(a*(width-1)+d*(height-1))))
    total -= _cut(width, p, width+1, p+1, bias, a, d, 1)
    total -= _cut(height, q, height+1, q+1, bias, d, a, 1)
    total -= _cut(v, u, width+q+1, height+p+1, bias, a, d, -1)
    return total//2880
