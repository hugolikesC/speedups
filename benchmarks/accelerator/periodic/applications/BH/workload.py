"""Track two gallery listening totals and usage of three rotating player racks."""

from itertools import cycle


def _step(maps, models):
    # The rack at the cleaning station returns to Maps. The two occupied
    # racks move on after playing the current clips, carrying their usage.
    return (
        (0, 0, 1, 0, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0, 1, 0, 0, 0),
        (maps, 0, 0, 1, 0, 0, 0, 0, 0),
        (0, models, 0, 0, 1, 0, 0, 0, 0),
        (maps, 0, 0, 0, 0, 0, 1, 0, 0),
        (0, models, 0, 0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    """Choose rack sizes, prior player-seconds and four pairs of tour clips."""
    # Split an integer into choices using fixed arithmetic across versions.
    ticket = 2 * abs(seed) + int(seed < 0)

    def pick(choices):
        nonlocal ticket
        ticket, index = divmod(104729 * ticket + 209759, choices)
        return index

    racks = (8 + pick(5), 13 + pick(5), 18 + pick(7))
    usage = tuple(n * (3600 + pick(18001)) for n in racks)
    gallery = (12000 + pick(60001), 12000 + pick(60001))
    # Standard, family, curator and short tours have different clip lengths.
    durations = ((145, 178), (100, 125), (180, 202), (74, 91))
    tours = tuple((a + pick(21), b + pick(21)) for a, b in durations)
    # Models serves the group that started one slot earlier, across repeats too.
    schedule = tuple(_step(tours[i][0], tours[i - 1][1]) for i in range(len(tours)))
    return racks + usage + gallery, schedule, ticks


def direct(state, schedule, ticks):
    """Play each slot and move the racks, with one listener per player."""
    if not ticks:
        return state
    a, b, desk, used_a, used_b, used_desk, maps, models = state
    clips = cycle((step[4][0], step[5][1]) for step in schedule)
    for _ in range(ticks):
        first, second = next(clips)
        heard_a = first * a
        heard_b = second * b
        maps += heard_a
        models += heard_b
        used_a, used_b, used_desk = used_desk, used_a + heard_a, used_b + heard_b
        a, b, desk = desk, a, b
    return a, b, desk, used_a, used_b, used_desk, maps, models
