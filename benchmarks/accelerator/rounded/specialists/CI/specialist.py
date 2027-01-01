"""Third signed moment for a video transfer with a fixed copy count."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    # The copied placement is integral, so move it inside the floor.
    # The expanded cube stores -3*copies and 3*lead in these two slots.
    a -= (-c[8] // 3) * d
    b += (c[5] // 3) * d
    # Negating a floor complements its remainder. Keep the small slate
    # offset, even for descending drift, and restore the sign of the cube.
    sign = 1
    if a < 0:
        a, b, sign = -a, d - 1 - b, -1
    low, high = b // d, (a * (n - 1) + b) // d
    result = n * high**3
    if low == high:
        return sign * result

    # Subtract each cube increment on the frames preceding that transition.
    # Transition i goes from low+i to low+i+1 at frame (d*i+offset)//a.
    offset = d * (low + 1) - b + a - 1
    if high - low <= 8:
        for i in range(high - low):
            t = low + i
            result -= (3*t*(t+1) + 1) * ((d*i + offset) // a)
        return sign * result

    # Carry twice the remaining correction. Its initial value per transition
    # is -2*(3*t*(t+1)+1)*y, with y the frame number. Subsequent swaps use
    # y*(A + 2*B*x + 6*C*x*x + y*(D + 6*E*x + 2*F*y)).
    A, B, C = -6*low*(low+1) - 2, -6*low - 3, -1
    D = E = F = acc = 0
    n, a, b, d = high - low, d, offset, a
    while n > 4:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a*(n-1) + b) // d
        z = v + h
        J = B + u*D
        L = E + u*F
        M = C + u*(E + L)
        # Sum the cubic on the upper line y = u*x + z.
        p0 = z * (A + z*(D + 2*z*F))
        p1 = u*A + 2*z*(J + 3*z*L)
        p2 = u*(B + J) + 6*z*M
        p3 = 2*u*(3*C + u*(2*E + L))
        tri = n*(n-1)//2
        acc += n*p0 + tri*(p1 + tri*p3) + tri*(2*n-1)*p2//3
        if not h:
            return sign * (result + acc//2)
        # Summing each excess increment up to its crossing gives another
        # polynomial in the same basis with the Euclidean remainder as divisor.
        q = 2*v + 1
        N = J + 3*q*L
        Q = A + q*D + (6*v*(v+1) + 2)*F
        A, B, C = N - M - Q, 3*L - D - 3*q*F, -F
        D, E, F = 3*M - N, -L, -M
        n, a, b, d = h, d, d - b + a - 1, a
    for x in range(n):
        y = (a*x + b)//d
        acc += y * (A + x*(2*B + 6*C*x) + y*(D + 6*E*x + 2*F*y))
    return sign * (result + acc//2)
