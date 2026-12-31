"""Projected battery reserves when allocating field recording equipment."""


def _pack(draw):
    family = (1, 1, 1, 2, 2, 3)[draw(6)]
    nominal = 24 * (family + draw(2))
    measured_wh = nominal * (72 + draw(29)) // 100
    charge = 100 if draw(4) == 0 else 30 + 5 * draw(15)
    due_day = 1 + draw(35)
    return due_day, charge, family, measured_wh


def _recorder(draw):
    family = (1, 1, 2, 2, 3)[draw(5)]
    idle = 10 + draw(31)
    recording = 12 * idle + 150 + 25 * draw(11)
    radio = recording + 1200 + 100 * draw(14)
    return idle, recording, radio, family


def _deployment(draw):
    minutes = 60 * (1 + draw(8))
    days = (1, 2, 3, 5, 7, 7, 10, 14, 21, 28)[draw(10)]
    reserve = (15 if days >= 10 else 5) + 5 * draw(3)
    sending = minutes // 30 + draw(6)
    return minutes, days, reserve, sending


def _reserve():
    _, charge, _, capacity = (("col", 0, k) for k in range(4))
    idle, recording, radio, _ = (("col", 1, k) for k in range(4))
    minutes, days, reserve, sending = (("col", 2, k) for k in range(4))

    # One percent of one watt-hour is 36,000 millijoules.
    usable = ("*", ("*", 36_000, capacity), ("-", charge, reserve))
    # Start with idle power all day, then add only the excess in active modes.
    record_extra = ("*", minutes, ("-", recording, idle))
    radio_extra = ("*", sending, ("-", radio, idle))
    daily = ("+", ("*", 1440, idle), ("+", record_extra, radio_extra))
    return ("-", usable, ("*", ("*", 60, days), daily))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 battery packs")
    state = seed & ((1 << 64) - 1)

    def draw(bound):
        # Fixed integer recurrence for reproducible draws across interpreters.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * bound) >> 64

    packs = tuple(_pack(draw) for _ in range(n))
    recorders = tuple(_recorder(draw) for _ in range(max(1, 2 * n // 3)))
    plans = tuple(_deployment(draw) for _ in range(max(1, n // 4)))
    edges = ((0, 2, "==", 3), (0, 0, ">", 1))
    return (packs, recorders, plans), edges, 2, _reserve()
