"""On-time parcel routing options for a shared transfer terminal."""


def _margin():
    kg, allowance = ("col", 0, 2), ("col", 0, 3)
    cutoff, supplement = ("col", 1, 2), ("col", 1, 3)
    ready, feeder_fee, feeder_rate, credit = (("col", 2, k) for k in range(4))
    base, rate, storage = (("col", 3, k) for k in range(3))

    fees = ("+", supplement, ("+", feeder_fee, base))
    available = ("-", ("+", allowance, credit), fees)
    transport = ("*", kg, ("+", feeder_rate, rate))
    holding = ("*", ("-", cutoff, ready), ("*", kg, storage))
    return ("-", ("*", 1000, ("-", available, transport)), holding)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected n between 1 and 8192")

    # Keep the integer draw sequence independent of library sampling changes.
    state = seed & ((1 << 64) - 1)

    def pick(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    parcels = []
    for _ in range(n):
        tier = (0, 0, 0, 1, 1, 2)[pick(6)]
        due = 1140 - 240 * tier + (0, 0, 0, 30, 60)[pick(5)]
        kg = 1 + min(pick(20), pick(20))
        allowance = 350 + 24 * kg + 115 * tier + pick(101) - 50
        parcels.append((tier, due, kg, allowance))

    # Tariffs give base cents, cents/kg, thousandths of a cent/kg/minute and ID.
    tariffs = tuple(
        (145 + pick(111), 7 + pick(9), 20 + pick(61), code)
        for code in range((n + 511) // 512)
    )

    # Spread the runs across eleven hours with quarter-hour booking slots.
    departures = (n + 127) // 128
    outbound = []
    for i in range(departures):
        cutoff = 480 + 15 * (44 * i // departures + pick(2))
        duration = 90 + 15 * pick(5)
        supplement = (40 if cutoff < 600 else 0) + (30 if duration <= 105 else 0)
        outbound.append((cutoff + duration, pick(len(tariffs)), cutoff, supplement))

    # Feeder times include unloading. Midday trips can offer a consolidation credit.
    trips = (n + 95) // 96
    feeders = []
    for i in range(trips):
        ready = 420 + 15 * (44 * i // trips + pick(2))
        credit = 5 * pick(6) if 660 <= ready < 900 else 0
        feeders.append((ready, 95 + pick(86), 4 + pick(8), credit))

    tables = (tuple(parcels), tuple(outbound), tuple(feeders), tariffs)
    edges = ((0, 1, ">=", 0), (1, 2, ">=", 0), (1, 1, "==", 3))
    return tables, edges, 0, _margin()
