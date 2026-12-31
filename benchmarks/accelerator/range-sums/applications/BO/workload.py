"""Total rectangular packing volume over every choice of three tray sizes."""


def generate(seed, n):
    """Select workshop dimensions in millimetres from an integer seed."""
    length = 220 + 10 * ((seed >> 3) & 7)
    width = 140 + 5 * (seed & 7)
    pitch = 16 + 2 * ((seed >> 6) & 3)
    depth = 32 + 2 * ((seed >> 8) & 7)
    base = 6 + ((seed >> 11) & 3)
    rise = 1 + ((seed >> 13) & 1)

    outer, middle, inner = ("var", 0), ("var", 1), ("var", 2)
    increase = ("*", pitch, outer)
    footprint = ("*", ("+", length, increase), ("+", width, increase))
    sizes = ("+", ("+", outer, middle), inner)
    height = ("+", depth + 3 * base, ("*", rise, sizes))
    bounds = ((n,), (0, 1), (0, 0, 1))
    return bounds, ("*", footprint, height)


def direct(bounds, expr):
    """Visit each stack once, adjusting the volume as the inner base thickens."""
    _, footprint, height = expr
    _, length, width = footprint
    initial_length, length_step = length[1], length[2][1]
    initial_width, width_step = width[1], width[2][1]
    initial_height, rise = height[1], height[2][1]
    total = 0
    for outer in range(bounds[0][0]):
        area = (initial_length + length_step * outer) * (initial_width + width_step * outer)
        increment = area * rise
        first = area * (initial_height + rise * outer)
        for middle in range(outer):
            volume = first + increment * middle
            for inner in range(middle):
                total += volume
                volume += increment
    return total
