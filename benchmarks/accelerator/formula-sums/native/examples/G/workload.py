"""Plan sorting time for a trial of square apple trays at an orchard.

The trial uses one full tray of each size. Tray x holds side + x apples
per row and has that many rows. Staff grade a tray by hand if it fits
the bench's fruit limit. Larger trays go through a conveyor that needs
setup for each tray and feeds one row at a time. The result is the total
number of seconds for the trays processed in sequence.
"""

from random import Random


SOURCE = (
    "sum(hand * (side + x)**2 if (side + x)**2 <= limit "
    "else setup + feed * (side + x) for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    side = rng.randint(4, 10)
    # Choose the bench capacity near the middle of the trial's size range.
    low = side + max(1, n // 3) - 1
    high = side + max(1, 2 * n // 3)
    params = {
        "n": n,
        "side": side,
        "limit": rng.randrange(low * low, high * high),
        "hand": rng.randint(2, 5),
        "setup": rng.randint(18, 36),
        "feed": rng.randint(1, 3),
    }
    return SOURCE, params


def direct(params):
    seconds = 0
    first = params["side"]
    for width in range(first, first + params["n"]):
        fruit = width * width
        if fruit <= params["limit"]:
            seconds += fruit * params["hand"]
        else:
            seconds += params["setup"]
            seconds += width * params["feed"]
    return seconds
