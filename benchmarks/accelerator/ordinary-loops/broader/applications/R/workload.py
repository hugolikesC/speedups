"""Count occupied space-days along a growing row of market stalls.

Each stall occupies a fixed number of marked spaces. The row starts with
a small stall and alternates between small and large. The first day opens
with a given number of stalls. Each following day adds one stall at the
end and retains all earlier stalls. A space occupied on two days counts
twice toward the total.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening_stalls = rng.randint(2, 16)
    small_spaces = rng.randint(1, 3)
    large_spaces = small_spaces + rng.randint(1, 3)
    return n, opening_stalls, small_spaces, large_spaces


def total(days, opening_stalls, small_spaces, large_spaces):
    space_days = 0
    for day in range(days):
        stalls = opening_stalls + day
        large = stalls // 2
        small = stalls - large
        space_days += small * small_spaces + large * large_spaces
    return space_days


def check(days, opening_stalls, small_spaces, large_spaces):
    # Charge each stall for all the days it stays open.
    space_days = 0
    for position in range(1, opening_stalls + days):
        spaces = small_spaces if position % 2 else large_spaces
        days_open = days - max(0, position - opening_stalls)
        space_days += spaces * days_open
    return space_days
