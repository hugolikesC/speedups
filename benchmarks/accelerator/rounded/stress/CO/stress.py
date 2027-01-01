"""Signed rebates with negative floor values throughout each interval."""


def _squares(n):
    return n * (n - 1) * (2 * n - 1) // 6


def _bands(n):
    d = n // 2 - 1
    # For even n = 2*d + 2, y starts at -3 for two positions, then
    # takes -2 and -1 for d positions each. Squaring adds 3 then 5
    # to the baseline of one on successively shorter prefixes.
    squares = n + 3 * (d + 2) + 5 * 2
    weighted = _squares(n) + _squares(d + 2) + _squares(2)
    return -9 * (n * (n + 1) // 2) - 1000000 * squares - 5 * weighted


def _cubes(m):
    # For x = 3*j + r the three values of x-y are 10*j + (2, 5, 8).
    # Their cubes sum to 3*z^3 + 54*z with z = 5*(2*j+1).
    # The first m odd cubes sum to m^2*(2*m^2-1). One extra index follows.
    odd_sum = m * m
    odd_cubes = odd_sum * (2 * odd_sum - 1)
    return -375 * odd_cubes - 270 * odd_sum - (10 * m + 2)**3


def cases():
    # Four -3s, three -2s and four -1s incur charges of -23, -15 and -9.
    rising = (11, 2, -21, 7, (-5, 0, 3, 0, 0, -1, 0, 0, 0, 0))
    # Charge -(x+1)*y^2. The index weights rise by 64^2 per block.
    falling = (256, -1, -1, 64, (0, 0, 0, 0, 0, -1, 0, 0, -1, 0))
    blocks = -(2080 + 4 * 6176 + 9 * 10272 + 16 * 14368)

    n = 10**15
    bands = (n, 1, -n, n // 2 - 1, (-9, -9, 0, 0, 0, -1000000, 0, 5, 0, 0))
    cubic = (n, -7, -4, 3, (0, 0, 0, 0, 0, 0, -1, 3, -3, 1))
    return (
        ("rising", rising, -173),
        ("falling", falling, blocks),
        ("bands", bands, _bands(n)),
        ("cubic", cubic, _cubes((n - 1) // 3)),
    )
