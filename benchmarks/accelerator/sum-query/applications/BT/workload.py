"""Time remaining after a second worker checks a delivery batch."""

from math import isqrt


SOURCE = "sum(slot[3] - batch[1] - (checker[1] + checker[2] * batch[2] + checker[3] * batch[3]) for slot in windows for batch in batches if slot[3] >= batch[1] for checker in checkers if checker[0] != batch[0])"


def direct(data):
    windows = data["windows"]
    batches = data["batches"]
    checkers = data["checkers"]
    return sum(
        slot[3] - batch[1] - (checker[1] + checker[2] * batch[2] + checker[3] * batch[3])
        for slot in windows
        for batch in batches if slot[3] >= batch[1]
        for checker in checkers if checker[0] != batch[0]
    )


def generate(seed, n):
    """Make outbound appointments, packing jobs and a second-check roster."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 batches")
    state = seed & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return state * limit >> 32

    staff = 1 + isqrt(n - 1)
    appointments = min(n, 2 * staff)

    def window(i):
        # Each appointment is served by one of seven five-minute departure waves.
        cutoff = 5 + 5 * (6 * i // max(1, appointments - 1))
        route = 12 + draw(34)
        closes = cutoff + route
        return closes - 15, closes, route, 60 * cutoff

    def batch():
        cartons = 1 + draw(16)
        fragile = draw(cartons + 1)
        packing = 60 + 60 * cartons + 30 * fragile + 30 * draw(5)
        return draw(staff), packing, cartons, fragile

    def checker(worker):
        experience = draw(3)
        setup = 45 - 10 * experience + 5 * draw(5)
        regular = 18 - 3 * experience + draw(5)
        extra = 16 - 4 * experience + draw(6)
        return worker, setup, regular, extra

    return {
        "windows": tuple(window(i) for i in range(appointments)),
        "batches": tuple(batch() for _ in range(n)),
        "checkers": tuple(checker(i) for i in range(staff)),
    }
