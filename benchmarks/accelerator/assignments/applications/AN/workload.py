"""Count parts and elapsed seconds on a two-bin packing carousel."""


NAMES = ("front_load", "back_load", "pieces", "seconds")
SOURCE = (
    "pieces += front_load\n"
    "seconds += 2 * front_load + 5\n"
    "front_load, back_load = back_load, front_load"
)


def generate(seed):
    """Choose two bin settings and a consistent mid-shift starting point."""
    code, first = divmod(2029 * seed, 7)
    code, second = divmod(code, 6)
    front_load = 12 + 4 * first
    back_load = 20 + 4 * second
    turns = code % 4096
    pairs, extra = divmod(turns, 2)
    pieces = pairs * (front_load + back_load)
    if extra:
        pieces += front_load
        front_load, back_load = back_load, front_load
    return front_load, back_load, pieces, 2 * pieces + 5 * turns


def direct(state, ticks):
    front_load, back_load, pieces, seconds = state
    for _ in range(ticks):
        pieces += front_load
        seconds += 2 * front_load + 5
        front_load, back_load = back_load, front_load
    return front_load, back_load, pieces, seconds
