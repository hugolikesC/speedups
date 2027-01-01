"""Sum a cubic in the index and one rounded quantity using exact integers."""


def _units(n, a, b, d):
    """Only the unweighted rounded count is needed."""
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * v + u * (n * (n - 1) // 2)
        # Count remaining strips from the top, measuring from the right.
        top = a * n + b
        if top < d:
            return total
        n, b = divmod(top, d)
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    p0, p1, A, p2, B, C, p3, D, E, F = c
    if n == 1:
        y = b // d
        return p0 + y * (A + y * (C + y * F))

    # Remove the pure index terms once. Each remaining term contains y.
    sx = n * (n - 1) // 2
    base = p0 * n + p1 * sx
    if p2:
        base += p2 * (sx * (2 * n - 1) // 3)
    if p3:
        base += p3 * sx * sx

    cubic = D or E or F
    if not (cubic or B or C):
        return base + A * _units(n, a, b, d) if A else base
    if not a:
        y = b // d
        return base + y * (n * (A + y * (C + y*F)) + sx * (B + y*E)
                           + D * (sx * (2*n - 1) // 3))

    # Write [z,k] for the falling product z...(z-k+1) divided by k!.
    # R = A*y + B*x*y + C*[y,2] + D*[x,2]*y + E*x*[y,2] + F*[y,3].
    # This basis stays integral under shifts, differences and strip sums.
    A += C + F
    B += D + E
    C = 2 * C + 6 * F
    D *= 2
    E *= 2
    F *= 6
    total = 0
    sign = 1

    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        w = v + h

        # Charge every x at y = u*x+w. Fold the full polynomial into
        # y times a quadratic or linear factor before summing it.
        sy = w * n + u * sx
        sxx = sx * (2 * n - 1) // 3
        sxy = w * sx + u * sxx
        if cubic:
            # Six times R/y after symbolic cancellation, valid even at y=0.
            z = w - 1
            uf = u * F
            rate = 3*C + (z-1)*F
            r0 = 6*A + z*rate
            r1 = 6*B - 3*D + z*(3*E + uf) + u*rate
            r2 = 3*D + u*(3*E + uf)
            amount = r0*sy + r1*sxy + r2*(w*sxx + u*sx*sx)
        else:
            amount = (2*A + (w-1)*C)*sy + (2*B + u*C)*sxy
        total += sign * amount
        if not h:
            return base + total // (6 if cubic else 2)

        # Remove the missing increases at levels t=0..h-1. Each affects
        # a prefix of length L = floor((d*t + d-b+a-1)/a). The increment
        # R(x,u*x+v+t+1)-R(x,u*x+v+t) has degree at most two.
        # Summing [x,k] over the prefix gives [L,k+1].
        if cubic:
            # The x term from x*(u*x+v) is (u+v)*x in this basis,
            # since x*x = 2*[x,2] + x.
            next_b = C + v*F
            A, B, C, D, E, F = (
                A + v*(C + next_b - F)//2,
                next_b,
                B + u*next_b + (u+v)*E + (u-1)*uf//2,
                F,
                E + uf,
                D + u*(2*E + uf),
            )
        else:
            A, B, C = A + v*C, C, B + u*C
        n, a, b, d = h, d, d - b + a - 1, a
        sx = n * (n - 1) // 2
        sign = -sign
