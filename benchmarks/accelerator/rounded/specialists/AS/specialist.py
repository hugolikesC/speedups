"""Total observation age weighted by the square of the report hour."""


def solve(n, a, b, d, c):
    # This logger has 2*d < a < 3*d and 0 <= b < d.
    # Report x costs ((a*x+b) % d) * (x+h)**2 with c[4] = -2*d*h.
    h = -c[4] // (2 * d)
    a -= 2 * d
    if n <= 12:
        total = 0
        for hour in range(h, h + n):
            total += b * hour * hour
            b += a
            if b >= d:
                b -= d
        return total

    # Take the smaller signed drift. Sum (a*x+b)*(x+h)**2 by
    # centering x, then correct each wrap by a signed interval d.
    if 2 * a > d:
        a -= d
    m = n - 1
    center = m + 2 * h
    age = a * m + 2 * b
    # X = 2*x-m has vanishing odd sums and sum X² = n*(n²-1)/3.
    # Scale both the initial sum and all corrections by 96.
    total = 4 * n * (3 * age * center * center + (n * n - 1) * (age + 2 * a * center))
    scale = -d
    if a < 0:
        # Negating a floor requires reflecting its intercept as well.
        a, b, scale = -a, d - 1 - b, d

    # Reverse columns and number wraps from the top. At row i the
    # allowed offsets j from the right satisfy a*j <= d*i + rem.
    # Weights stay squares (p*i + q*j + k)**2. Each exchange at
    # least halves the denominator by choosing the nearer quotient.
    n, rem = divmod(a * m + b, d)
    p, q, k = 0, 1, -m - h
    while n > 1:
        step, slope = divmod(d, a)
        base, b = divmod(rem, a)
        base += 1
        d, a = a, slope
        reverse = 2 * a > d
        if reverse:
            step += 1
            a, b = d - a, d - 1 - b

        # Strip off w = step*i + base cells. Twelve times the sum
        # of (u+q*j)**2 across w cells is w*(3*(2*u+q*(w-1))**2
        # + q*q*(w*w-1)). Center i so the odd powers disappear.
        m = n - 1
        drift = p + step * q
        width = step * m + 2 * base
        mid = (p + drift) * m + 4 * k + 2 * q * (base - 1)
        fixed = width * (3 * mid * mid + q * q * (width * width - 4))
        spread = width * (p * p + drift * drift) + step * (p + drift) * mid
        total += scale * n * (fixed + 2 * (n * n - 1) * spread)

        # Reflect the residual rows. A negative slope subtracts cells
        # below w and reverses the direction of the new row coordinate.
        n, rem = divmod(a * m + b, d)
        if not n:
            return total // 96
        if reverse:
            scale = -scale
            k += drift * m + q * (base - n)
            p, q = q, -drift
        else:
            k += drift * m + q * (base + n - 1)
            p, q = -q, -drift

    if n:
        width = 1 + rem // a
        mid = 2 * k + q * (width - 1)
        total += 8 * scale * width * (3 * mid * mid + q * q * (width * width - 1))
    return total // 96
