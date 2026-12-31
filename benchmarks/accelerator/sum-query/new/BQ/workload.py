"""Price single seating options at a timed board game café."""

SOURCE = "sum(party[1] * (ticket[1] - tray[1]) + party[2] * (ticket[2] - tray[2]) - ((ticket[0] + 1) * gap[2] + gap[3] + party[3] + tray[3]) for party in parties for gap in openings if party[0] <= gap[0] for ticket in tickets if ticket[0] < gap[1] for tray in trays if tray[0] == ticket[3])"


def direct(data):
    parties = data["parties"]
    openings = data["openings"]
    tickets = data["tickets"]
    trays = data["trays"]
    return sum(
        party[1] * (ticket[1] - tray[1])
        + party[2] * (ticket[2] - tray[2])
        - ((ticket[0] + 1) * gap[2] + gap[3] + party[3] + tray[3])
        for party in parties
        for gap in openings if party[0] <= gap[0]
        for ticket in tickets if ticket[0] < gap[1]
        for tray in trays if tray[0] == ticket[3]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Use integer draws so the same seed reproduces the same offers.
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    # Seats requested, adults, children and one voucher per party in cents.
    sizes = (1, 2, 2, 2, 3, 3, 4, 4, 4, 5, 6, 7, 8)
    vouchers = (0, 0, 0, 0, 100, 150, 250)
    parties = []
    for _ in range(n):
        size = sizes[draw(len(sizes))]
        adults = 1 + draw(min(size, 3))
        parties.append((size, adults, size - adults, vouchers[draw(len(vouchers))]))

    # A repeating day sheet of table capacities and free five-minute blocks.
    # The last two fields are occupancy cost per block and a fixed cleaning fee.
    schedule = ((8, 25), (2, 12), (4, 19), (6, 7), (4, 13),
                (2, 18), (6, 24), (4, 6), (4, 12), (2, 25))
    openings = []
    for i in range((n + 1) // 2):
        seats, blocks = schedule[i % len(schedule)]
        cost = 18 + 6 * seats + draw(25)
        cleaning = 50 + 10 * seats + 5 * draw(11)
        openings.append((seats, blocks, cost, cleaning))

    # Four visit durations, each with three refreshment tiers.
    tickets = []
    for i in range(min(n, 12)):
        blocks = 6 * (1 + i // 3)
        tier = i % 3
        adult = 450 + 55 * blocks + 300 * tier
        child = 250 + 45 * blocks + 220 * tier
        tickets.append((blocks, adult, child, tier))

    # Six recipes per tier with adult and child food costs plus tray setup.
    trays = []
    for i in range(min(n, 18)):
        tier = i % 3
        adult = 140 + 120 * tier + draw(120)
        child = 95 + 85 * tier + draw(90)
        trays.append((tier, adult, child, 35 + 5 * draw(19)))

    return {"parties": tuple(parties), "openings": tuple(openings),
            "tickets": tuple(tickets), "trays": tuple(trays)}
