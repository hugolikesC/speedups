"""Price independent festival stage calls with a lead, hands and radios."""


def generate(seed, n):
    """Return call sheets, offers, eligibility rules and a cost in cents."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Draw from the high bits using only integer operations.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    # Lead craft, paid preparation blocks, block rate and tool allowance.
    crafts = (0, 0, 0, 1, 1, 2, 2, 3, 4)
    leads = []
    for _ in range(n):
        craft = crafts[draw(len(crafts))]
        prep = draw(4) + int(craft in (2, 4))
        rate = 25 * (49 + 3 * craft + draw(35))
        leads.append((craft, prep, rate, 500 * draw(7)))

    # Stage, required craft, minimum hands excluding the lead, call blocks.
    # Calls draw from represented crafts. The two main stages need larger teams.
    calls = []
    minimums = (2, 2, 3, 3, 4, 4, 5, 6)
    for _ in range(n):
        stage = 1 + draw(8)
        craft = leads[draw(n)][0]
        extra = 2 if stage <= 2 else 0
        hands = minimums[draw(len(minimums))] + extra
        calls.append((stage, craft, hands, 4 + extra + draw(13)))

    # A standing house crew and kit cover the largest minimum on the sheet.
    # Team rows give each hand's rate, hands, paid briefing blocks and travel.
    teams = [(1125, 8, 1, 2500)]
    sizes = (2, 3, 4, 4, 5, 6, 6, 7, 8, 10, 12)
    for _ in range(n // 2):
        hands = sizes[draw(len(sizes))]
        travel = 250 * hands + 500 * draw(9)
        teams.append((850 + 25 * draw(19), hands, draw(3), travel))

    # Delivery, rebate, capacity after reserving one radio, price per radio.
    kits = [(500, 0, 8, 425)]
    capacities = (3, 4, 5, 6, 7, 7, 8, 9, 11, 15)
    for _ in range(n // 4):
        spare = capacities[draw(len(capacities))]
        delivery = 500 + 125 * spare + 250 * draw(5)
        kits.append((delivery, 250 * draw(4), spare, 350 + 25 * draw(17)))

    edges = ((0, 1, "==", 0), (0, 2, "<=", 1), (2, 1, "<=", 2))
    blocks = ("col", 0, 3)
    count = ("col", 2, 1)
    lead_time = ("+", blocks, ("col", 1, 1))
    lead_cost = ("+", ("*", lead_time, ("col", 1, 2)), ("col", 1, 3))
    hand_time = ("+", blocks, ("col", 2, 2))
    hand_rate = ("*", count, ("col", 2, 0))
    team_cost = ("+", ("*", hand_time, hand_rate), ("col", 2, 3))
    radios = ("*", ("+", count, 1), ("col", 3, 3))
    kit_cost = ("+", radios, ("-", ("col", 3, 0), ("col", 3, 1)))
    total = ("+", ("+", lead_cost, team_cost), kit_cost)
    return (tuple(calls), tuple(leads), tuple(teams), tuple(kits)), edges, 0, total
