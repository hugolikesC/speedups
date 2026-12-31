"""Daily record intake and three generations of full archive snapshots."""


def _day(rate, batch, added, save):
    # Feed count, pending records, three snapshots, retained records, writes.
    feeds = (1, 0, 0, 0, 0, 0, 0, added)
    if save:
        return (
            feeds,
            (0, 0, 0, 0, 0, 0, 0, 0),
            (rate, 1, 1, 0, 0, 0, 0, batch),
            (0, 0, 1, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0),
            (rate, 1, 1, 0, -1, 1, 0, batch),
            (rate, 1, 1, 0, 0, 0, 1, batch),
        )
    return (
        feeds,
        (rate, 1, 0, 0, 0, 0, 0, batch),
        (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 0, 0, 0),
        (0, 0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    # A fixed integer generator makes parameter choices reproducible.
    cursor = seed

    def draw(low, high):
        nonlocal cursor
        cursor = (6364136223846793005 * cursor + 1442695040888963407) & ((1 << 64) - 1)
        return low + ((cursor * (high - low + 1)) >> 64)

    previous_feeds = draw(40, 240)
    added = draw(1, 6)
    rates = tuple(draw(12, 48) if i < 5 else draw(3, 12) for i in range(7))
    batches = tuple(draw(100, 1200) if i < 5 else draw(20, 160) for i in range(7))
    schedule = tuple(
        _day(rates[i], batches[i], added if i == 6 else 0, i in (0, 2, 4))
        for i in range(7)
    )

    # Start on Monday morning. The three retained copies were made last
    # Monday, Wednesday and Friday, before the Sunday onboarding.
    intake = tuple(previous_feeds * rate + batch for rate, batch in zip(rates, batches))
    oldest = draw(100000, 180000)
    middle = oldest + intake[1] + intake[2]
    newest = middle + intake[3] + intake[4]
    pending = intake[5] + intake[6]
    retained = oldest + middle + newest
    state = (previous_feeds + added, pending, newest, middle, oldest, retained, 0)
    return state, schedule, ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    feeds, pending, newest, middle, oldest, retained, written = state
    days = []
    for step in schedule:
        save = step[2][1]
        intake = step[2] if save else step[1]
        days.append((save, intake[0], intake[-1], step[0][-1]))

    for day in range(ticks):
        save, rate, batch, added = days[day % 7]
        pending += feeds * rate + batch
        if save:
            size = newest + pending
            retained += size - oldest
            written += size
            newest, middle, oldest = size, newest, middle
            pending = 0
        feeds += added
    return feeds, pending, newest, middle, oldest, retained, written
