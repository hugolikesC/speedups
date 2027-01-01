"""Exact squared error for the two drifting cursors of the unit ramp."""


def _count(n, start, phase, inverse, Q):
    """Count start <= x < n with P*x congruent to phase modulo Q."""
    first = start + (phase*inverse-start) % Q
    return (n+Q-1-first)//Q


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Use at most three quadratic sums and fixed-cost endpoint corrections."""
    if not n:
        return 0
    unit = yes[0]                     # Q²
    if n == 1:
        return unit                   # Initial columns are -1 and 0.
    a, b, d = left
    p, q, r = right

    # The first rate is (P*2^21 + alpha)/(Q*2^21), 0 < alpha < 2Q.
    P, Q = a >> 21, d >> 21
    if n <= 3:
        # The second cursor is still ahead by less than a sample.
        e = Q*((a+b)//d + (p+q)//r) - 2*P
        cost = unit + e*e
        if n == 3:
            e = Q*((2*a+b)//d + (2*p+q)//r) - 4*P
            cost += e*e
        return cost

    # Subtract the nearest whole samples per tick from both clocks
    # and the ideal ramp. This preserves both the gap and the error,
    # and gives the summation routine a small initial slope.
    whole = 1 if P+P < 3*Q else 2
    P -= whole*Q
    a -= whole*d
    p -= whole*r

    # The lead starts above 1/3 and at most 1/2. Each cursor drifts
    # by less than 2^-20 per tick, so the first 2^16 ticks are safely
    # before the crossing. While z-y is a bit, write h=Q*y-P*x
    # and k=Q*z-P*x. The error is h+k. Since k-h is either 0 or Q,
    # its square separates into (2h²+Qh) + (2k²-Qk).
    complete, sign = 0, 1
    if n > 65536:
        m = (q*d-b*r)//(a*r-p*d) + 1
        if n > m:
            # Through m ticks, z-y is a bit. The forward difference
            # C(x,y+1)-C(x,y) equals the extra cost of averaging, for
            # C(x,t) = 2Q²t² - (Q²+4PQx)t. Past m, only hold applies.
            mixed = -4*P*Q
            hold = (0, 0, 0, 4*P*P, 2*mixed, 4*unit, 0, 0, 0, 0)
            change = (0, 0, -unit, 0, mixed, 2*unit, 0, 0, 0, 0)
            return (cubic(n, a, b, d, hold) + cubic(m, p, q, r, change)
                    - cubic(m, a, b, d, change))
    else:
        # Divide in stages. Test each monotone integer offset for
        # constancy on the common P/Q grid. For the second cursor
        # use x=1 as the start. Its offsets at 0 and 1 are both in
        # [0,Q), so substituting the latter at zero preserves z(0).
        alpha = a - (P << 21)
        scale = 3**14
        beta = P*scale-p
        u, v = b >> 21, (q-beta)//scale
        rise = ((b+alpha*(n-1)) >> 21) - u
        fall = v - (q-beta*(n-1))//scale

        # If an offset moves exactly once, only one residue changes
        # after the move. Correct that residue and keep a fixed grid.
        if rise == 1 or fall == 1:
            inverse = pow(P, -1, Q)
            if rise == 1:
                # The first residual jumps from w-Q to w.
                w = u+1
                start = ((w << 21)-b+alpha-1)//alpha
                hits = _count(n, start, -w, inverse, Q)
                complete += hits*(4*Q*w-unit)
            if fall == 1:
                # The second residual drops from v to v-Q.
                start = (q-v*scale)//beta+1
                hits = _count(n, start, -v, inverse, Q)
                complete += hits*(3*unit-4*Q*v)
        if rise <= 1:
            a, b, d = P, u, Q
        if fall <= 1:
            p, q, r = P, v, Q

    if d == Q and r == Q:
        # Both projections succeeded. In a period of Q ticks, coprime
        # P,Q make h a permutation of u-Q+1 through u, likewise k and v.
        # Their doubled means are U,V and both variances are (Q²-1)/12.
        cycles, n = divmod(n, Q)
        if n+n > Q:
            # Subtract the suffix using x=0,-1,-2,... and restore x=0.
            cycles += 1
            n = Q-n+1
            a = p = P = -P
            sign = -1
            complete += unit
        if cycles:
            U, V = 2*u-Q+1, 2*v-Q+1
            complete += cycles*Q*(3*(U*(U+Q)+V*(V-Q))+2*(unit-1))//6
        if n <= 1:
            return complete + sign*n*unit
        if n <= 3:
            e = Q*((P+u)//Q + (P+v)//Q) - 2*P
            tail = unit + e*e
            if n == 3:
                e = Q*((2*P+u)//Q + (2*P+v)//Q) - 4*P
                tail += e*e
            return complete + sign*tail

        # At half-grid spacing the two floors collapse to a single
        # floor. For residue t=(P*x+u)%Q the extra bit switches at
        # t=Q-(v-u), exactly where 2*t+carry first reaches Q.
        gap = 2*(v-u)-Q
        if -3 <= gap <= 1:
            weights = (0, 0, 0, 4*P*P, -4*P*Q, unit, 0, 0, 0, 0)
            tail = cubic(n, 2*P, 2*u+(gap > 0), Q, weights)
            if gap < -1:
                # For a gap one residue short, the doubled slope adds
                # a spurious Q at t=ceil(Q/2), at most once in this tail.
                t = (Q+1)//2
                if (t-u)*pow(P, -1, Q) % Q < n:
                    tail += 4*Q*(t-u)-unit
            return complete + sign*tail

    # Fuse the two x² terms into the left sum. This also works when
    # just one of the original clocks projects onto the ideal grid.
    mixed = -4*P*Q
    first = (0, 0, unit, 4*P*P, mixed, 2*unit, 0, 0, 0, 0)
    second = (0, 0, -unit, 0, mixed, 2*unit, 0, 0, 0, 0)
    return complete + sign*(cubic(n, a, b, d, first) + cubic(n, p, q, r, second))
