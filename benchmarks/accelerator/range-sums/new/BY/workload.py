"""Point-mass moment of inertia of a tiered rotating display wall."""


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer from 0 through 10**12")
    layout = seed * 2654435761
    grams = 500 + 25 * (layout & 15)
    half_pitch = 100 + 5 * ((layout >> 8) & 7)
    tier_pitch = 200 + 10 * ((layout >> 13) & 7)
    clearance = 150 + 10 * ((layout >> 20) & 7)

    tier, column = ("var", 0), ("var", 1)
    x = ("*", half_pitch, ("-", ("*", 2, column), tier))
    y = ("+", clearance, ("*", tier_pitch, tier))
    expr = ("*", grams, ("+", ("*", x, x), ("*", y, y)))
    return ((n,), (1, 1)), expr


def direct(bounds, expr):
    """Accumulate each tile's contribution about the pivot."""
    (tiers,), (top_width, extra) = bounds
    _, grams, squares = expr
    x = squares[1][1]
    y = squares[2][1]
    half_pitch, twice = x[1], x[2][1][1]
    clearance, tier_pitch = y[1], y[2][1]

    total = 0
    for tier in range(tiers):
        height = clearance + tier_pitch * tier
        height_squared = height * height
        for column in range(top_width + extra * tier):
            offset = half_pitch * (twice * column - tier)
            total += grams * (offset * offset + height_squared)
    return total
