"""River ferry crossing distances and the remaining weekly mileage allowance."""

from random import Random


NAMES = ("next_m", "opposite_m", "shift_m", "weekly_left_m")
SOURCE = (
    "shift_m += next_m\n"
    "weekly_left_m -= next_m\n"
    "next_m, opposite_m = opposite_m, next_m"
)


def generate(seed):
    """Start partway through a shift, with either bank as the next departure."""
    bits = Random(seed).getrandbits
    next_m = 350 + 25 * bits(7)
    opposite_m = next_m + 25 * (1 + bits(4))
    if bits(1):
        next_m, opposite_m = opposite_m, next_m
    # Each completed round trip returned to the current bank. Any extra
    # crossing came from the opposite bank.
    shift_m = bits(3) * (next_m + opposite_m) + bits(1) * opposite_m
    weekly_left_m = 1000 * (80 + bits(9)) - shift_m
    return next_m, opposite_m, shift_m, weekly_left_m


def direct(state, ticks):
    next_m, opposite_m, shift_m, weekly_left_m = state
    for _ in range(ticks):
        shift_m += next_m
        weekly_left_m -= next_m
        next_m, opposite_m = opposite_m, next_m
    return next_m, opposite_m, shift_m, weekly_left_m
