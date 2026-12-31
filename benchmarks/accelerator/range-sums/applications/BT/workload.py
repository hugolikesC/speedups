"""Duration of an audition queue containing every contiguous cue window."""


def generate(seed, n):
    # Grid spacing and silent lead-in are independent project settings in ms.
    spacings = (20, 25, 40, 50, 100)
    leaders = (100, 150, 250, 400, 500, 750)
    profile, grid = divmod(seed, len(spacings))
    _, leader = divmod(profile, len(leaders))
    bounds = ((n,), (1, 1))
    blocks = ("+", ("-", ("var", 0), ("var", 1)), 1)
    expr = ("+", ("*", blocks, spacings[grid]), leaders[leader])
    return bounds, expr


def direct(bounds, expr):
    ((count,), (extra, slope)) = bounds
    _, scaled, silence = expr
    _, blocks, spacing = scaled
    inclusive = blocks[2]
    total = 0
    for last in range(count):
        end_ms = (last + inclusive) * spacing + silence
        for first in range(extra + slope * last):
            total += end_ms - first * spacing
    return total
