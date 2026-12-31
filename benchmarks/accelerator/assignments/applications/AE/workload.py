"""An art studio trolley circulating between printing, mounting and packing."""

from random import Random


NAMES = ("load", "next_load", "third_load", "travel", "next_travel", "third_travel",
         "transfers", "seconds")
SOURCE = (
    "transfers += load\n"
    "seconds += travel + 10 + 8 * load\n"
    "load, next_load, third_load = next_load, third_load, load\n"
    "travel, next_travel, third_travel = next_travel, third_travel, travel"
)


def generate(seed):
    rng = Random(seed)
    trays = (rng.randint(1, 12), rng.randint(1, 12), rng.randint(0, 12))
    travel = (rng.randint(25, 70), rng.randint(30, 90), rng.randint(45, 120))
    rounds = rng.randrange(25)
    transfers = rounds * sum(trays)
    seconds = rounds * (sum(travel) + 30) + 8 * transfers
    return trays + travel + (transfers, seconds)


def direct(state, ticks):
    load, next_load, third_load, travel, next_travel, third_travel, transfers, seconds = state
    for _ in range(ticks):
        transfers += load
        seconds += travel + 10 + 8 * load
        load, next_load, third_load = next_load, third_load, load
        travel, next_travel, third_travel = next_travel, third_travel, travel
    return load, next_load, third_load, travel, next_travel, third_travel, transfers, seconds
