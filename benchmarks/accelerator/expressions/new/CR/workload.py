"""Replay ceramic firing bills under alternative studio booking offers."""


def generate(seed, n):
    """Create offer, metered firing and original price-card tables."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    # Stable integer draws independent of library sampling algorithms.
    state = seed % 2_147_483_646 + 1

    def draw(bound):
        nonlocal state
        state = (48_271 * state) % 2_147_483_647
        return state * bound // 2_147_483_647

    # A price card covers a set of historical firings at one studio.
    prices = []
    for card in range(1, (n + 23) // 24 + 1):
        off_peak = 9 + draw(10)
        peak = off_peak + 5 + draw(15)
        fee = 100 + 25 * draw(9)
        prices.append((card, peak, off_peak, fee))

    # Each meter records the energy in the two billing periods separately.
    runs = []
    for i in range(n):
        minutes = 15 * (16 + draw(37))
        energy = minutes * (30 + draw(51)) + draw(100)
        peak_wh = energy * draw(21) // 20
        runs.append((i // 24 + 1, minutes, peak_wh, energy - peak_wh))

    # Longer reservations typically cost more up front.
    offers = []
    for number in range(1, (n + 31) // 32 + 1):
        half_hours = 10 + draw(17)
        rate = 10 + draw(14)
        fee = 75 + 15 * half_hours + 25 * draw(7)
        offers.append((number, 30 * half_hours, rate, fee))

    # Savings in thousandths of one cent. Both meter registers are
    # billed at the same rate in a qualifying alternative booking.
    rate = ("col", 0, 2)
    peak = ("*", ("col", 1, 2), ("-", ("col", 2, 1), rate))
    off_peak = ("*", ("col", 1, 3), ("-", ("col", 2, 2), rate))
    fees = ("*", 1000, ("-", ("col", 2, 3), ("col", 0, 3)))
    expr = ("+", ("+", peak, off_peak), fees)
    edges = ((0, 1, ">=", 1), (1, 0, "==", 0))
    return (tuple(offers), tuple(runs), tuple(prices)), edges, 0, expr
