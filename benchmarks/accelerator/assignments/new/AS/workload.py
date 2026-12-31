"""Track a modulated delay tap in integer sample positions."""

from random import Random


NAMES = ("delay", "read_head", "block", "change", "following")
SOURCE = """delay += change
read_head += block - change
change, following = following, -1 * change"""


def generate(seed):
    rng = Random(seed)
    delay = rng.randint(240, 4800)
    read_head = rng.randint(4800, 960000) - delay
    block = rng.choice((64, 128, 256, 512))
    a, b = rng.randint(1, 3), rng.randint(1, 3)
    change, following = rng.choice(((a, b), (b, -a), (-a, -b), (-b, a)))
    return delay, read_head, block, change, following


def direct(state, ticks):
    delay, read_head, block, change, following = state
    for _ in range(ticks):
        delay += change
        read_head += block - change
        change, following = following, -1 * change
    return delay, read_head, block, change, following
