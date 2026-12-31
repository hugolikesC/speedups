"""Compare possible private climbing lessons by opening hour."""


def generate(seed, n):
    """Return n wall openings, n past lessons and n instructor quotes."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Use a fixed integer recurrence and scale the high bits for each draw.
    state = seed & 0xFFFFFFFF

    def choose(options):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return options[(state * len(options)) >> 32]

    hours = (8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 17, 18, 18, 19, 19, 20)
    openings = []
    for slot in range(n):
        hour = choose(hours)
        if hour >= 17:
            available = choose((2, 3, 4, 4, 5, 6))
            wall_rate = choose((200, 225, 250))
        else:
            available = choose((3, 4, 4, 5, 6, 6, 8))
            wall_rate = choose((125, 150, 175))
        openings.append((slot, hour, available, wall_rate))

    # Past lessons describe demand, including repeated purchases of a package.
    lessons = []
    for _ in range(n):
        duration = choose((2, 3, 4, 4, 4, 6, 6, 8))
        party = choose((1, 1, 2, 2, 2, 3, 4))
        per_guest = 500 + duration * (800 - 75 * (party - 1))
        rentals = choose(range(party + 1))
        lessons.append((duration, party, per_guest, rentals))

    # Each quote covers one entire opening. Some slots attract several or none.
    quotes = []
    for quote in range(n):
        slot, hour, _, _ = choose(openings)
        coach_rate = choose((650, 800, 950, 1100)) + (150 if hour >= 17 else 0)
        callout = choose((0, 0, 300, 500, 800))
        quotes.append((quote, slot, coach_rate, callout))

    edges = ((0, 2, ">=", 0), (0, 0, "==", 1))
    admission = ("*", ("col", 1, 1), ("col", 1, 2))
    shoe_hire = ("*", 400, ("col", 1, 3))
    rate = ("+", ("col", 0, 3), ("col", 2, 2))
    expense = ("+", ("col", 2, 3), ("*", ("col", 1, 0), rate))
    margin = ("-", ("+", admission, shoe_hire), expense)
    return (tuple(openings), tuple(lessons), tuple(quotes)), edges, 1, margin
