"""Exact listening totals for three rotating racks and four tour variants."""


def _exposure(u, v, w, z, blocks, tail):
    """Sum one gallery's durations by slot position for blocks and a nonempty tail."""
    # Each rack hears the four phases in reverse cyclic order. At nine or
    # more leftover slots, subtract the unplayed suffix from a full block.
    if tail >= 9:
        end = (blocks + 1) * (u + v + w + z)
        return end - (v if tail == 9 else 0), end - (w if tail < 11 else 0), end - z
    base = blocks * (u + v + w + z) if blocks else 0
    if tail < 3:
        return base + u, base + (v if tail == 2 else 0), base
    if tail < 6:
        return base + u + (z if tail > 3 else 0), base + v + (u if tail > 4 else 0), base + w
    return (base + u + z + (w if tail > 6 else 0),
            base + v + u + (z if tail > 7 else 0),
            base + w + v)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    a, b, c, used_a, used_b, used_c, maps, models = state
    first, second, third, fourth = schedule
    blocks, tail = divmod(ticks, 12)
    if not tail:
        per_maps = blocks * (first[4][0] + second[4][0] + third[4][0] + fourth[4][0])
        per_models = blocks * (first[5][1] + second[5][1] + third[5][1] + fourth[5][1])
        both = per_maps + per_models
        players = a + b + c
        return (a, b, c, used_a + a * both, used_b + b * both, used_c + c * both,
                maps + players * per_maps, models + players * per_models)
    # Maps sees racks a, c, b. Models sees b, a, c over the same slots.
    ma, mc, mb = _exposure(first[4][0], second[4][0], third[4][0], fourth[4][0], blocks, tail)
    nb, na, nc = _exposure(first[5][1], second[5][1], third[5][1], fourth[5][1], blocks, tail)
    ma *= a
    mb *= b
    mc *= c
    na *= a
    nb *= b
    nc *= c
    used_a += ma + na
    used_b += mb + nb
    used_c += mc + nc
    maps += ma + mb + mc
    models += na + nb + nc
    rotation = tail % 3
    if rotation == 1:
        return c, a, b, used_c, used_a, used_b, maps, models
    if rotation == 2:
        return b, c, a, used_b, used_c, used_a, maps, models
    return a, b, c, used_a, used_b, used_c, maps, models
