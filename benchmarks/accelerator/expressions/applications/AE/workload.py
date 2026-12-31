"""Compare restart times for a library's delayed loan reminders."""


def generate(seed, n):
    """Return restart samples, queued notices, contact profiles and a query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    state = seed % 2_147_483_646 + 1

    def draw(bound):
        # Integer-only sampling keeps the sequence independent of library versions.
        nonlocal state
        state = 48_271 * state % 2_147_483_647
        return state * bound // 2_147_483_647

    contacts = max(1, 3 * n // 4)
    profiles = []
    for contact in range(contacts):
        route = draw(10)
        if route < 6:  # One email covers every title.
            channel, first, extra = 0, 15 + draw(106), 0
        elif route < 9:  # Text messages can require more segments.
            channel, first, extra = 1, 2 + draw(24), 1 + draw(3)
        else:  # A recorded call reads out each additional title.
            channel, first, extra = 2, 30 + draw(91), 8 + draw(11)
        profiles.append((contact, channel, first, extra))

    minutes = max(1, n // 32)
    notices = []
    for i in range(n):
        contact = i if i < contacts else draw(contacts)
        # Some notices were already waiting when service stopped at second zero.
        ready = -15 * draw(121) if draw(8) == 0 else 15 * (1 + draw(4 * minutes))
        titles = (1, 1, 1, 2, 2, 3, 4, 5)[draw(8)]
        allowance = (300, 900, 1800, 3600)[draw(4)]
        notices.append((ready, contact, titles, allowance))

    starts = []
    for minute in range(1, minutes + 1):
        for _ in range(min(n, 4)):
            warmup = 45 + draw(76) if draw(4) == 0 else 4 + draw(17)
            gateway = 1 + draw(15)
            starts.append((minute, 60 * minute, warmup, gateway))

    cutoff, warmup, gateway = (("col", 0, j) for j in (1, 2, 3))
    ready, titles, allowance = (("col", 1, j) for j in (0, 2, 3))
    first, extra = ("col", 2, 2), ("col", 2, 3)
    dispatch = ("+", cutoff, ("+", warmup, gateway))
    delivery = ("+", first, ("*", ("-", titles, 1), extra))
    slack = ("-", ("+", ready, allowance), ("+", dispatch, delivery))
    tables = (tuple(starts), tuple(notices), tuple(profiles))
    edges = ((0, 1, ">=", 0), (1, 1, "==", 0))
    return tables, edges, 0, ("*", titles, slack)
