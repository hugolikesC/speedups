"""Forecast guest-facing minutes along a repeating ride station rota."""


def generate(seed, n, m, horizon):
    """Return successors, signed minutes and rotation requests."""
    mask = (1 << 64) - 1
    state = seed & mask

    def choose(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    # Typical guest contact minutes in a twenty-minute block. Smaller
    # teams use the first few posts, starting with greeting and support.
    profile = (17, 4, 13, 7, 12, 16, 3, 9, 14)
    successor = []
    balance = []
    opening = []
    base = 0
    while base < n:
        remaining = n - base
        if remaining <= len(profile):
            posts, phases = remaining, 1
        else:
            posts = 3 + choose(5)
            # Leave room for a final team of at least three people.
            phases = min(4 + choose(10), (remaining - 3) // posts)
        opening.extend(range(base, base + posts))
        for phase in range(phases):
            following = base + ((phase + 1) % phases) * posts
            # Everyone advances by the same amount, preventing double bookings.
            shift = 1
            if posts >= 3 and choose(5) == 0:
                shift = 2 + choose(posts - 2)
            demand = choose(5) - 2
            for station in range(posts):
                successor.append(following + (station + shift) % posts)
                minutes = profile[station] + demand + choose(3) - 1
                balance.append(minutes - 10)
        base += posts * phases

    # New rosters start at opening. Handover requests can start mid-round.
    starts = [opening[choose(len(opening))] if choose(3) == 0 else choose(n)
              for _ in range(m)]
    shortest = horizon // 2
    span = horizon - shortest + 1
    queries = tuple((x, horizon if i == 0 else shortest + choose(span))
                    for i, x in enumerate(starts))
    return tuple(successor), tuple(balance), queries


def direct(nxt, cost, queries):
    replies = []
    for slot, count in queries:
        delta = 0
        for _ in range(count):
            delta += cost[slot]
            slot = nxt[slot]
        replies.append((slot, delta))
    return tuple(replies)
