"""Quote early check-in for standard rooms under observed turnover times."""


def generate(seed, n):
    """Return alternative quotes, the turnover ledger and pooled service trials."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    state = seed & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    # The desk quotes half-hour slots from noon through 2 pm.
    fees = (2600, 2200, 1800, 1400, 1000)
    quotes = []
    turns = []
    for turn_id in range(n):
        checkout = 660 + 15 * (draw(5) + draw(5) - 4)
        walk = 2 + draw(9)
        rate = (24, 30, 36, 42)[draw(4)]
        turns.append((turn_id, checkout, walk, rate))
        requested = draw(len(fees))
        flexible = draw(3) != 0
        for slot in range(requested, min(requested + 1 + flexible, len(fees))):
            arrival = 720 + 30 * slot
            available = arrival - checkout - walk
            quotes.append((available, turn_id, arrival, fees[slot]))

    # A single service record keeps its cleaning, inspection and wait together.
    trials = []
    for _ in range(n):
        clean = 16 + draw(14) + draw(14)
        inspect = 3 + draw(4) + (clean >= 35)
        wait = (0, 0, 0, 5, 10, 15)[draw(6)]
        trials.append((clean, inspect, wait, clean + inspect + wait))

    tables = (tuple(quotes), tuple(turns), tuple(trials))
    edges = ((0, 1, "==", 0), (0, 0, ">=", 3))
    fee = ("col", 0, 3)
    walk, rate = ("col", 1, 2), ("col", 1, 3)
    active = ("+", ("col", 2, 0), ("col", 2, 1))
    premium = ("*", rate, ("+", walk, active))
    return tables, edges, 2, ("-", fee, premium)
