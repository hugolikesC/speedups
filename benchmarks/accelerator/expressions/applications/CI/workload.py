"""Screening options and expected margins for a festival programme."""


def generate(seed, n):
    """Build films, presentations, time slots and auditorium-day plans."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 films")

    # Explicit integer draws keep the sequence independent of library versions.
    state = seed & 0xFFFFFFFF

    def draw(lo, hi):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return lo + ((state * (hi - lo + 1)) >> 32)

    films = []
    presentations = []
    for film in range(n):
        section = draw(0, 3)
        ticket = (1100, 1250, 1400, 1750)[section]
        fill = draw(35, 74) + 6 * section
        films.append((film, section, ticket, fill))

        runtime = (60 if section == 0 else 80) + 5 * draw(0, 12)
        rights = 100 * (draw(110, 420) + 35 * section)
        block = runtime + 15  # Room turnover is required for every show.
        presentations.append((block, rights, film, 0))
        if draw(0, 3) == 0:
            discussion = 5 * draw(4, 7)
            honorarium = 100 * draw(100, 300)
            presentations.append((block + discussion, rights, film, honorarium))

    plans = []
    slots = []
    for plan in range((n + 3) // 4):
        seats = 10 * draw(7, 32)
        holds = draw(2, seats // 8)
        charge = 5 * draw(12, 32)
        plans.append((seats, holds, plan, charge))
        for show in range(min(4, n - len(slots))):
            minutes = 15 * draw(6, 12)
            premium = (-150, 0, 150, 250)[show]
            rent = seats * 70 + minutes * 90 + 25 * max(0, premium)
            slots.append((rent, premium, minutes, plan))

    tables = tuple(films), tuple(presentations), tuple(slots), tuple(plans)
    edges = ((0, 0, "==", 2), (1, 0, "<=", 2), (2, 3, "==", 2))

    capacity = ("-", ("col", 3, 0), ("col", 3, 1))
    attendance100 = ("*", capacity, ("col", 0, 3))
    price = ("+", ("col", 0, 2), ("col", 2, 1))
    net = ("-", price, ("col", 3, 3))
    fixed = ("+", ("+", ("col", 1, 1), ("col", 1, 3)), ("col", 2, 0))
    margin100 = ("-", ("*", attendance100, net), ("*", 100, fixed))
    return tables, edges, 1, margin100
