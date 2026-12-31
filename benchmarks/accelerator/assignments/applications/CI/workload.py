"""Cut paired timber strips for progressively larger screen frames."""

from random import Random


NAMES = ("length", "following", "pitch", "kerf", "balance", "usable", "loss")
SOURCE = (
    "balance -= 2 * (length + kerf)\n"
    "usable += 2 * length\n"
    "loss += 2 * kerf\n"
    "length, following = following, length + pitch"
)


def generate(seed):
    rng = Random(seed)
    length = rng.randint(250, 850)
    following = rng.randint(500, 1400)
    pitch = rng.randint(5, 30)
    kerf = rng.randint(2, 4)
    # A previous order used this blade and some of the issued stock.
    pairs = rng.randint(0, 60)
    usable = 2 * pairs * rng.randint(250, 1200)
    loss = 2 * pairs * kerf
    balance = 1000 * rng.randint(200, 950) - usable - loss
    return length, following, pitch, kerf, balance, usable, loss


def direct(state, ticks):
    length, following, pitch, kerf, balance, usable, loss = state
    for _ in range(ticks):
        balance -= 2 * (length + kerf)
        usable += 2 * length
        loss += 2 * kerf
        length, following = following, length + pitch
    return length, following, pitch, kerf, balance, usable, loss
