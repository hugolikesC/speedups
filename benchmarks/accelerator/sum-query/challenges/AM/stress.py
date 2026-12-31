"""Handwritten constant and cancellation queries with direct integer answers."""


def cases():
    punches = ((1, 0, 0, -1), (1, 0, 0, -1), (2, -4, 0, 1),
               (0, 0, 0, 0), (2, -4, 0, 1))
    yield (
        "copies",
        "sum(1 for punch in punches)",
        {"punches": punches},
        sum(1 for punch in punches),
    )

    # Eight independent dimensions. Each table is nonempty.
    dates = ((1, 0, 0, 0), (2, 0, 0, 0), (3, 0, 0, 0), (4, 0, 0, 0))
    teams = ((3, 0, 0, 0), (4, 0, 0, 0), (5, 0, 0, 0), (6, 0, 0, 0))
    rooms = ((7, 0, 0, 0), (7, 0, 0, 0), (8, 0, 0, 0), (9, 0, 0, 0))
    shifts = ((0, 8, 0, 0), (1, 12, 0, 0))
    menus = ((0, 2, 0, 0), (1, 3, 0, 0))
    kits = ((0, 2, 3, 0), (1, 4, 6, 0))
    areas = ((1, 1, 0, 0), (2, 2, 0, 0))
    passes = ((1, -2, 0, 1), (2, 2, 0, 1))
    yield (
        "free",
        "sum(0 for day in dates for team in teams for room in rooms for shift in shifts for menu in menus for kit in kits for area in areas for ticket in passes)",
        {"dates": dates, "teams": teams, "rooms": rooms, "shifts": shifts,
         "menus": menus, "kits": kits, "areas": areas, "passes": passes},
        sum(0 for day in dates for team in teams for room in rooms for shift in shifts
            for menu in menus for kit in kits for area in areas for ticket in passes),
    )

    permits = ()
    yield (
        "void",
        "sum(19 for team in teams for permit in permits if permit[1] == team[0] for room in rooms)",
        {"teams": teams, "permits": permits, "rooms": rooms},
        sum(19 for team in teams for permit in permits if permit[1] == team[0]
            for room in rooms),
    )

    bills = ((1, 3, 0, 0), (1, 3, 0, 0), (2, 7, 0, 1), (3, 1, 0, 0))
    rates = ((0, 1, 0, -1), (1, 1, 0, 4), (1, 2, 0, 0), (2, 5, 0, -1))
    claims = ((1, 0, -1, 2), (1, 0, -1, 2), (2, 1, 0, 4), (2, 0, 4, 5))
    quarters = ((1, 0, 0, 0), (2, 0, 0, 0), (3, 0, 0, 0))
    yield (
        "rebate",
        "sum(-7 for bill in bills for rate in rates if bill[0] == rate[1] for claim in claims if claim[2] != rate[3] for quarter in quarters)",
        {"bills": bills, "rates": rates, "claims": claims, "quarters": quarters},
        sum(-7 for bill in bills for rate in rates if bill[0] == rate[1]
            for claim in claims if claim[2] != rate[3] for quarter in quarters),
    )

    turns = ((1, 0, 0, -2), (2, 0, 0, 0), (2, 0, 0, 0), (3, 0, 0, 2))
    quotas = ((0, 5, 3, 1), (2, 8, 3, 1), (2, 8, 3, 1))
    yield (
        "wide",
        "sum((-1000000 * 1000000) * (1000000 - (-1000000)) * (999999 + 1) for turn in turns for quota in quotas if turn[3] <= quota[0])",
        {"turns": turns, "quotas": quotas},
        sum((-1000000 * 1000000) * (1000000 - (-1000000)) * (999999 + 1)
            for turn in turns for quota in quotas if turn[3] <= quota[0]),
    )

    ledger = ((0, 9, -2, 1000000), (1, -3, 1, -5), (2, 11, 5, -1000000))
    tags = ((-2, 0, 17, 0), (-2, 0, 17, 0), (2, 0, -5, 1), (5, 1, 0, 2))
    yield (
        "annulled",
        "sum((7 - 7) * row[3] * tag[2] + row[1] - 5 for row in ledger for tag in tags if row[2] >= tag[0])",
        {"ledger": ledger, "tags": tags},
        sum((7 - 7) * row[3] * tag[2] + row[1] - 5
            for row in ledger for tag in tags if row[2] >= tag[0]),
    )

    entries = ((-1000000, 3, -1, 7), (7, 4, 1, 5), (7, 4, 1, 5))
    adjustments = ((0, 4, 0, -1), (2, 999999, 3, 0), (3, -8, 0, 2))
    yield (
        "folded",
        "sum((debit[0] + fee[1]) * (debit[0] - fee[1]) - (debit[0] * debit[0] - fee[1] * fee[1]) + 3 for debit in entries for fee in adjustments if debit[2] < fee[3])",
        {"entries": entries, "adjustments": adjustments},
        sum((debit[0] + fee[1]) * (debit[0] - fee[1])
            - (debit[0] * debit[0] - fee[1] * fee[1]) + 3
            for debit in entries for fee in adjustments if debit[2] < fee[3]),
    )

    april = ((0, 2, 3, 1), (0, 2, 3, 1), (0, 4, 1, 2), (2, 1, -1, 4), (-1, 0, 0, 0))
    may = ((2, 3, 0, 1), (2, 0, 1, 1), (1, 2, 3, 4))
    june = ((2, 3, -4, 1), (3, -2, 0, 1), (4, 5, 3, 2))
    yield (
        "balanced",
        "sum((a[0] - 1) * (a[0] + 1) * (b[1] - 2) * (b[1] + 2) * (c[2] - 3) * (c[2] + 3) for a in april for b in may for c in june)",
        {"april": april, "may": may, "june": june},
        sum((a[0] - 1) * (a[0] + 1) * (b[1] - 2) * (b[1] + 2)
            * (c[2] - 3) * (c[2] + 3) for a in april for b in may for c in june),
    )
