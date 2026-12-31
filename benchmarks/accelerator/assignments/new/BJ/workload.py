"""Six-second transfers from alternating parcel lanes to a takeaway belt."""

from random import Random


NAMES = ("hopper", "pocket", "bypass", "refill", "sent", "parcel_seconds")
SOURCE = (
    "sent += pocket\n"
    "hopper, pocket = refill, hopper + bypass\n"
    "bypass, refill = refill, bypass\n"
    "parcel_seconds += 6 * (hopper + pocket)"
)


def generate(seed):
    rng = Random(seed)
    bypass = rng.randint(1, 8)
    refill = rng.randint(1, 8)
    hopper = rng.randint(0, bypass)
    pocket = rng.randint(0, 2 * refill)
    return hopper, pocket, bypass, refill, 0, 0


def direct(state, ticks):
    hopper, pocket, bypass, refill, sent, parcel_seconds = state
    for _ in range(ticks):
        sent += pocket
        hopper, pocket = refill, hopper + bypass
        bypass, refill = refill, bypass
        parcel_seconds += 6 * (hopper + pocket)
    return hopper, pocket, bypass, refill, sent, parcel_seconds
