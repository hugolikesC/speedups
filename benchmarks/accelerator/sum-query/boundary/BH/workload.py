"""Budget differences across feasible festival pitch quotes, in cents."""

SOURCE = "sum(bid[3] - pitch[1] - bid[1] * (pitch[2] + bid[2] * pitch[3]) for bid in bids for pitch in pitches if pitch[0] >= bid[0])"


def direct(data):
    bids = data["bids"]
    pitches = data["pitches"]
    return sum(
        bid[3] - pitch[1] - bid[1] * (pitch[2] + bid[2] * pitch[3])
        for bid in bids
        for pitch in pitches if pitch[0] >= bid[0]
    )


def generate(seed, n):
    """Return vendor requirements and an inventory of fixed-depth pitches."""
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows")
    state = (7919 * seed + 123) % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    # Four-bay pitches anchor each end of an aisle. Footfall affects rent.
    layout = (4, 1, 1, 1, 2, 1, 1, 3, 1, 1, 2, 1, 1, 2, 1, 4)
    pitches = []
    bids = []
    for i in range(n):
        place = i % len(layout)
        if place == 0:
            traffic = draw(4)
        bays = layout[place]
        setup = 100 * (8 + 3 * bays + draw(6))
        rent = 100 * bays * (45 + 9 * traffic + draw(11))
        socket = 50 * (6 + traffic + draw(4))
        pitches.append((bays, setup, rent, socket))

        category = draw(100)
        if category < 42:
            required = 1
        elif category < 74:
            required = 2
        elif category < 92:
            required = 3
        else:
            required = 4
        days = 1 + draw(4)
        outlets = draw(required + 3)
        daily_budget = required * (60 + draw(36)) + outlets * (3 + draw(6))
        budget = 100 * (8 + draw(19) + days * daily_budget)
        bids.append((required, days, outlets, budget))

    # Inventory arrives in listing order, independent of physical position.
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        pitches[i], pitches[j] = pitches[j], pitches[i]
    return {"bids": tuple(bids), "pitches": tuple(pitches)}
