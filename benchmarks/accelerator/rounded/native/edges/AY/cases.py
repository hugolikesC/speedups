"""Opposing charges near the signed register cutoff of 2**62."""


def cases():
    rows = []
    root = 1 << 31
    for sign in (-1, 1):
        # The index charge and constant-height credit both have magnitude
        # n*y, successively 2**62 - 1, 2**62 and (2**31 + 1)**2.
        for n, y in ((root - 1, root + 1), (root, root), (root + 1, root + 1)):
            c = (sign * (y - n + 1), 2 * sign, -sign) + (0,) * 7
            rows.append((n, 0, y, 1, c))

        # Four times the difference of consecutive fourth powers sums
        # to 2**62. Shifting the phase changes 32 floor values per unit.
        for shift in (-1, 0, 1):
            b = ((1 << 28) - 16) * 1024 + 512 + shift
            c = (4, 16, -(1 << 19), 24, 0, 0, 16, 0, 0, 0)
            rows.append((1 << 15, 1, b, 1024, tuple(sign * v for v in c)))

        # The two signed heights are opposites. Their doubled cubes
        # straddle the cutoff as k changes, leaving only the index fee.
        for k in (1321122, 1321123, 1321124):
            c = (0, sign, 0, 0, 0, 0, 0, 0, 0, 2)
            rows.append((2, 2 * sign * k, -sign * k, 1, c))

        # A single residual strip begins at x=16 in both orientations.
        # Translation adds -16*p*2**20 and its opposite to an initial 1.
        for shift in (-1, 0, 1):
            p = (1 << 38) + shift
            a = 17 * p + sign
            b = -17 * 16 * p + (1 if sign == 1 else 32)
            c = (0, 0, 1 - (1 << 19), 0, 0, 1 << 19, 0, 0, 0, 0)
            rows.append((17, a, b, 17, c))
    return tuple(rows)
