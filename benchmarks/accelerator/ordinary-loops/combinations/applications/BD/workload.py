"""Count seconds of paired visible and thermal coverage in a wetland survey.

Two cameras photograph one sector each second, starting together at sector
zero. Each holds its view for a fixed number of seconds, then advances to
the next sector in the same circular order. Only views of the same sector
can be paired. An empty survey yields zero and equal dwell times pair every
second, including the first second after both cameras turn.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    visible_dwell = rng.choice((8, 10, 12, 15, 20, 30, 45, 60))
    thermal_dwell = rng.choice((10, 12, 15, 20, 25, 30, 40, 60))
    sectors = rng.choice((6, 8, 10, 12, 18, 24, 36))
    return n, visible_dwell, thermal_dwell, sectors


def total(n, visible_dwell, thermal_dwell, sectors):
    return sum(
        (second // visible_dwell) % sectors == (second // thermal_dwell) % sectors
        for second in range(n)
    )


def check(n, visible_dwell, thermal_dwell, sectors):
    """Accumulate whole intervals between turns, advancing both cameras on ties."""
    visible = thermal = 0
    next_visible = visible_dwell
    next_thermal = thermal_dwell
    elapsed = paired = 0
    while elapsed < n:
        end = min(next_visible, next_thermal, n)
        if visible == thermal:
            paired += end - elapsed
        if end == next_visible:
            visible = (visible + 1) % sectors
            next_visible += visible_dwell
        if end == next_thermal:
            thermal = (thermal + 1) % sectors
            next_thermal += thermal_dwell
        elapsed = end
    return paired
