"""Top surface area of panelled treads on a flared display staircase."""


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("expected zero through a trillion treads")
    profile, width_code = divmod(seed, 6)
    profile, depth_code = divmod(profile, 8)
    profile, growth_code = divmod(profile, 4)
    half_width = 50 + 10 * width_code
    top_depth = 200 + 10 * depth_code
    growth = 5 + 2 * growth_code
    taper = 2 + profile % 5

    tread, panel = ("var", 0), ("var", 1)
    start = ("+", top_depth, ("*", growth, tread))
    left = ("+", start, ("*", taper, panel))
    right = ("+", start, ("*", taper, ("+", panel, 1)))
    expr = ("*", half_width, ("+", left, right))
    return ((n,), (1, 1)), expr


def direct(bounds, expr):
    half_width = expr[1]
    left = expr[2][1]
    start = left[1]
    top_depth, growth = start[1], start[2][1]
    taper = left[2][1]
    total = 0
    for tread in range(bounds[0][0]):
        depth = top_depth + growth * tread
        for _ in range(tread + bounds[1][0]):
            # Each panel's right edge is its neighbor's left edge.
            next_depth = depth + taper
            total += half_width * (depth + next_depth)
            depth = next_depth
    return total
