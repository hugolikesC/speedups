"""Output and idle capacity of an indexed shirt folding line."""

from random import Random


NAMES = ("lanes", "incoming", "following", "sleeves", "hem", "banding",
         "finished", "idle_slots")

SOURCE = """finished += banding
idle_slots += 3 * lanes - sleeves - hem - banding
sleeves, hem, banding = incoming, sleeves, hem
incoming, following = following, incoming"""


def generate(seed):
    rng = Random(seed)
    lanes = rng.randint(2, 6)
    incoming = rng.randint(1, lanes)
    following = rng.randint(1, lanes)
    sleeves = rng.randint(0, lanes)
    hem = rng.randint(0, lanes)
    banding = rng.randint(0, lanes)

    # A prior run from empty has discharged this many rows, plus three
    # feeds still in transit. Each finished shirt used three stage slots.
    rows = rng.randint(0, 2000)
    capacity = rows * lanes
    finished = rng.randint(capacity // 2, capacity)
    used = 3 * finished + 2 * banding + hem
    idle_slots = 3 * lanes * (rows + 3) - used
    return lanes, incoming, following, sleeves, hem, banding, finished, idle_slots


def direct(state, ticks):
    lanes, incoming, following, sleeves, hem, banding, finished, idle_slots = state
    for _ in range(ticks):
        finished += banding
        idle_slots += 3 * lanes - sleeves - hem - banding
        sleeves, hem, banding = incoming, sleeves, hem
        incoming, following = following, incoming
    return lanes, incoming, following, sleeves, hem, banding, finished, idle_slots
