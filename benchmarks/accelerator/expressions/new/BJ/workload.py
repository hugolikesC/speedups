"""Replay club bids for extra indoor court hours against staffing options."""


def generate(seed, n):
    """Return opening windows, bids, cover quotes and the margin query."""
    # Specify the integer sequence so draws do not depend on library versions.
    state = seed % 2_147_483_646 + 1

    def draw(limit):
        nonlocal state
        state = (48_271 * state) % 2_147_483_647
        return state % limit

    windows = []
    bids = []
    for key in range(n):
        normal = 540 if draw(7) < 2 else 480
        slots = 1 + draw(4)
        overhead = 50 * (6 + draw(13))
        windows.append((key, normal - 30 * slots, slots, overhead))
        for _ in range(1 + draw(2)):
            courts = 1 + draw(6)
            rate = 50 * (16 + draw(17))
            setup = 250 * draw(4)
            bids.append((key, courts, rate, setup))

    cover = []
    for i in range((n + 3) // 4):
        # The standing crew can cover even the earliest advertised window.
        ready = 360 if i == 0 else 360 + 15 * draw(11)
        crew = 1 + draw(2)
        wage = 50 * (21 + draw(12))
        callout = 250 * draw(5)
        cover.append((ready, crew, wage, callout))

    tables = (tuple(windows), tuple(bids), tuple(cover))
    edges = ((0, 0, "==", 0), (0, 1, ">=", 0))
    income = ("*", ("col", 1, 1), ("col", 1, 2))
    payroll = ("*", ("col", 2, 1), ("col", 2, 2))
    margin = ("-", ("-", income, ("col", 0, 3)), payroll)
    fixed = ("+", ("col", 1, 3), ("col", 2, 3))
    expr = ("-", ("*", ("col", 0, 2), margin), fixed)
    return tables, edges, 2, expr
