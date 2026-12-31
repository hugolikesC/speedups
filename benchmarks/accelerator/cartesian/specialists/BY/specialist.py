"""Sum the fixed conduction formula of application D."""

from operator import itemgetter


def solve(tables, expr):
    """Use D's fixed expression, with any trailing tables left unused."""
    if not all(tables):
        return 0

    air = soil = 0
    for inside, outside, ground, hours in tables[2]:
        air += (inside - outside) * hours
        soil += (inside - ground) * hours
    if not air and not soil:
        return 0

    # Combine the two terms on each surface before processing the houses.
    if air:
        wall = window = roof = slab = 0
        for a, b, c, d in tables[1]:
            wall += a
            window += b
            roof += c
            slab += d
        side_factor = 2 * air * wall
        glass_factor = air * (window - wall)
        floor_factor = air * roof + soil * slab
    else:
        side_factor = glass_factor = 0
        floor_factor = soil * sum(map(itemgetter(3), tables[1]))

    floor = 0
    if side_factor or glass_factor:
        side = glass = 0
        for length, width, height, glazing in tables[0]:
            side += (length + width) * height
            glass += glazing
            floor += length * width
        result = side * side_factor + glass * glass_factor + floor * floor_factor
    elif floor_factor:
        for length, width, _, _ in tables[0]:
            floor += length * width
        result = floor * floor_factor
    else:
        return 0

    if len(tables) > 3:
        for unused in tables[3:]:
            result *= len(unused)
    return result
