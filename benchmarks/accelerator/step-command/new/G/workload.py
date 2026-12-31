"""Seasonal bike allocations and the number of planned inspections."""

from random import Random


def _season(dr, dl, rail_rate, lake_rate):
    ds = -dr - dl
    # Inspections use the stock after redistribution. Stored bikes get one.
    adjustment = rail_rate * dr + lake_rate * dl + ds
    return (
        (1, 0, 0, 0, dr),
        (0, 1, 0, 0, dl),
        (0, 0, 1, 0, ds),
        (rail_rate, lake_rate, 1, 1, adjustment),
    )


def generate(seed, ticks):
    """Begin with winter stock at the railway, lakeside and storage depot."""
    rng = Random(seed)
    draw = rng.getrandbits
    state = (24 + draw(3), 5 + draw(3), 20 + draw(3), draw(12))

    # Each pair gives the two station targets relative to winter.
    spring = (4 + draw(2), 4 + draw(2))
    summer = (-1 - draw(2), 14 + draw(2))
    autumn = (2 + draw(1), 2 + draw(1))
    schedule = (
        _season(spring[0], spring[1], 6, 4),
        _season(summer[0] - spring[0], summer[1] - spring[1], 5, 10),
        _season(autumn[0] - summer[0], autumn[1] - summer[1], 7, 3),
        _season(-autumn[0], -autumn[1], 4, 1),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Apply each season literally, moving bikes before counting checks."""
    if not ticks:
        return state
    rail, lake, stored, checks = state
    moves = tuple(
        (a[4], b[4], c[4], rates[0], rates[1])
        for a, b, c, rates in schedule
    )
    years, extra = divmod(ticks, 4)
    for _ in range(years):
        for dr, dl, ds, rail_rate, lake_rate in moves:
            rail += dr
            lake += dl
            stored += ds
            checks += rail_rate * rail + lake_rate * lake + stored
    for dr, dl, ds, rail_rate, lake_rate in moves[:extra]:
        rail += dr
        lake += dl
        stored += ds
        checks += rail_rate * rail + lake_rate * lake + stored
    return rail, lake, stored, checks
