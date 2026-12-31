"""A signed linear RGB feedback layer and its additive composite."""


def generate(seed, ticks):
    """Choose an initial pixel and a recurring sequence of tint and exposure settings."""
    stream = seed & 0xffffffff

    def draw(bound):
        nonlocal stream
        stream = (1664525 * stream + 1013904223) & 0xffffffff
        return (stream * bound) >> 32

    state = tuple(draw(4096) for _ in range(6))
    schedule = []
    for _ in range(3 + draw(5)):
        lift = draw(7) - 3
        warmth = draw(17) - 8
        green = draw(11) - 5
        dr, dg, db = lift + warmth, lift + green, lift - warmth
        w = 1 + draw(4)
        # Both halves read the old layer. The composite receives the tinted copy.
        schedule.append((
            (0, 1, 0, 0, 0, 0, dr),
            (0, 0, 1, 0, 0, 0, dg),
            (1, 0, 0, 0, 0, 0, db),
            (0, w, 0, 1, 0, 0, w * dr),
            (0, 0, w, 0, 1, 0, w * dg),
            (w, 0, 0, 0, 0, 1, w * db),
        ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Render each layer in order with signed integer channel values."""
    if not ticks:
        return state
    red, green, blue, out_r, out_g, out_b = state
    settings = tuple((step[0][-1], step[1][-1], step[2][-1], step[3][1])
                     for step in schedule)
    complete, tail = divmod(ticks, len(settings))
    for cycle in range(complete + (tail != 0)):
        passes = settings if cycle < complete else settings[:tail]
        for dr, dg, db, weight in passes:
            red, green, blue = green + dr, blue + dg, red + db
            out_r += weight * red
            out_g += weight * green
            out_b += weight * blue
    return red, green, blue, out_r, out_g, out_b
