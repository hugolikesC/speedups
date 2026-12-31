"""Place successive, alternately turned sheets along a panoramic print."""

from random import Random


NAMES = ("paper_x", "trim_x", "width", "left", "right", "bleed")
SOURCE = (
    "trim_x = paper_x + width - right - bleed\n"
    "left, right = right, left\n"
    "paper_x = trim_x - left - bleed"
)


def generate(seed):
    """Use tenths of a millimetre in a common artwork coordinate system."""
    rng = Random(seed)
    width = rng.choice((2100, 2159, 2794, 2970, 4200, 5940))
    left, right = rng.randint(30, 60), rng.randint(65, 115)
    if rng.randrange(2):
        left, right = right, left
    bleed = rng.randint(20, 50)
    trim_x = rng.randint(0, 1000)
    paper_x = trim_x - left - bleed
    return paper_x, trim_x, width, left, right, bleed


def direct(state, ticks):
    """Advance one sheet per tick, retaining the shared cut guide."""
    paper_x, trim_x, width, left, right, bleed = state
    for _ in range(ticks):
        trim_x = paper_x + width - right - bleed
        left, right = right, left
        paper_x = trim_x - left - bleed
    return paper_x, trim_x, width, left, right, bleed
