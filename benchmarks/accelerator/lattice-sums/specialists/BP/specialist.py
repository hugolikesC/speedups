"""Sum both leader lengths together by counting the first column of each row.

Write H=-y, K=-z, arm length L and row pitch P. The gap is below one row,
so K equals H or H+1. Define F(j)=L*j+P*j*(j+1)/2. The price per column is

    F(K) - F(H-1).

This counts each occupied row from H to K once. The first pass starts at
the final pair of rows and corrects for columns preceding each row change.
The two inverse schedules have the same slope. Reducing them in tandem
cancels their common quadratic in the column number at every step.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    slope, start, width = left
    upper = right[1]
    arm, pitch = yes[0], -yes[2]
    if n <= 4:
        gap = start-upper
        length = 0
        for _ in range(n):
            row, remainder = divmod(start, width)
            single = arm - pitch*row
            length += 2*single + pitch if remainder < gap else single
            start += slope
        return length

    # The initial heights are -low and -high. A guide first reaches its
    # (j+1)st new row at column 1 + floor((width*j + remainder)/rise).
    rise = -slope
    low, r = divmod(start, width)
    high, s = divmod(upper, width)
    span = rise*(n-1) + width-1
    m = (span-r)//width
    k = (span-s)//width
    last = arm + pitch*(m-low)
    if k-high != m-low:
        last = 2*last + pitch

    # Use doubled units. For the first guide add back missing subtractions
    # from F(H-1). For the second, remove missing contributions to F(K).
    # The remaining work is the difference of two sums of
    # Q(x,y) = y*(A + 2*B*x + C*y), with E replacing A in the second.
    answer = 2*n*last
    A = 2*(arm - pitch*low)
    E = 2*(arm + pitch*(1-high))
    B, C = pitch, 0
    a, b, c, d = width, rise+r, rise+s, rise

    while True:
        # m and k were computed with the same slope and length. The
        # previous two remainders differed by less than their divisor,
        # so these two counts can differ by at most one.
        if m <= 2 and k <= 2:
            if m:
                row = b//d
                answer += row*(A+C*row)
                if m == 2:
                    row = (a+b)//d
                    answer += row*(A+2*B+C*row)
            if k:
                row = c//d
                answer -= row*(E+C*row)
                if k == 2:
                    row = (a+c)//d
                    answer -= row*(E+2*B+C*row)
            return answer//2

        # Remove a possible extra endpoint to keep the domains aligned.
        if m > k:
            row = (a*k+b)//d
            answer += row*(A+2*B*k+C*row)
            m = k
        elif k > m:
            row = (a*m+c)//d
            answer -= row*(E+2*B*m+C*row)

        u, a = divmod(a, d)
        v, b = divmod(b, d)
        w, c = divmod(c, d)
        if 2*a > d:
            # Reflect both floors by -floor(t/d) = floor((d-1-t)/d).
            u, a = -1-u, d-a
            v, b, w, c = -v, d-1-b, -w, d-1-c
            A, E, B = -A, -E, -B

        n = m
        span = a*(n-1)
        m = (span+b)//d
        k = (span+c)//d
        p, q = v+m, w+k
        t = n*(n-1)//2
        G = B+u*C
        # Sum Q(x,u*x+p) minus its counterpart at u*x+q.
        if p == q:
            answer += (A-E)*(n*p+u*t)
        else:
            answer += n*(p*(A+C*p)-q*(E+C*q)) + t*(u*(A-E)+2*G*(p-q))
        if not (m or k):
            return answer//2

        # Crossing residual level j+1 adds A+(2*v+2*j+1)*C+2*G*x.
        # Subtract its sum over the first ceil((d*(j+1)-b)/a) columns.
        # This gives another Q in j and the prefix length. The denominator
        # at least halves, so the paired descent takes logarithmic work.
        A, E = G-A-(2*v+1)*C, G-E-(2*w+1)*C
        B, C = -C, -G
        shift = d+a-1
        a, b, c, d = d, shift-b, shift-c, a
