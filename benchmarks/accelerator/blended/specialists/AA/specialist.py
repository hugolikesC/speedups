"""Bakery handling fees from up to three prefixes of one tray schedule."""


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, (_, price, _), credit), trolley = expr
    weeks, intro, standard = -price[5], price[6], price[7]
    # Orders start at three to six trays. Even the smallest rack holds
    # eight and any trolley minimum is strictly larger than the rack.
    if n == 1:
        return intro * (b // d)

    # Split the price into a full-run rate and an introductory adjustment.
    if n <= weeks:
        rate = intro
        weeks = 0
    else:
        rate = standard
    adjustment = intro - standard

    # Once a rack overflows, discount every tray and add back the discount
    # on the first rack. Earlier orders get their entire discount back.
    rack, discount = -credit[5], credit[6][1]
    last = (a * (n - 1) + b) // d
    before = fixed = 0
    if last > rack:
        before = ((rack + 1) * d - b + a - 1) // a
        rate -= discount
        fixed = (n - before) * rack * discount
        if trolley and last >= -trolley[5]:
            start = (-trolley[5] * d - b + a - 1) // a
            fixed += (n - start) * trolley[6]
    elif last * d <= b:
        return last * (rate * n + adjustment * weeks)

    # For each prefix length m, sum floor((a*x+b)/d) over x < m.
    # All three prefixes share the same Euclidean reduction. Keep twice
    # the variable fee so the arithmetic progressions need no division.
    twice, sign = 0, 1
    slope, r = 0, a  # Weekly growth is always below one full tray.
    while True:
        base, s = divmod(b, d)
        # Complement a steep residual to halve the next divisor or better.
        # floor((r*x+s)/d) = x - floor(((d-r)*x+d-1-s)/d).
        if 2 * r > d:
            slope += 1
            r, s = d - r, d - 1 - s
            direction = -1
        else:
            direction = 1

        # With maximum residual height h, the occupied area is m*h minus
        # the sum of the first indices attaining levels 1 through h.
        h = (r * (n - 1) + s) // d
        part = rate * n * (slope * (n - 1) + 2 * (base + direction * h))
        if weeks:
            early = (r * (weeks - 1) + s) // d
            unit = slope * (weeks - 1) + 2 * (base + direction * early)
            part += adjustment * weeks * unit
            weeks = early
        if before:
            small = (r * (before - 1) + s) // d
            unit = slope * (before - 1) + 2 * (base + direction * small)
            part += discount * before * unit
            before = small
        twice += sign * part
        if not h:
            break

        # First index for level j+1 is floor((d*j+d+r-1-s)/r).
        n, a, b, d = h, d, d + r - 1 - s, r
        slope, r = divmod(a, d)
        sign *= -direction
    return fixed + twice // 2
