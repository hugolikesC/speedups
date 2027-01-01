"""Total time in seconds to offload camera cards after a series of shoots.

Shoot x records a fixed opening sequence and x equal-length takes. Each shoot
starts with empty cards. Footage can span cards. A long session needs a second
copy, and some productions also read back that copy for extended sessions.

A dock processes cards serially at 100 MB per second. Each pass includes time
to open the files on each card. The crew finishes all passes on a card before
swapping it out, so only cards beyond the initial slots incur a swap delay.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opener = rng.randint(8, 20)
    take = rng.randint(3, 8)
    seconds_per_minute = rng.randint(8, 20)
    mb_per_minute = 100 * seconds_per_minute
    capacity = rng.choice((30000, 60000))
    slots = rng.choice((2, 4))
    open_files = rng.randint(2, 8)
    swap = rng.randint(15, 45)

    # A recording exactly at the copy limit still needs just one pass.
    copy_limit = rng.choice((60, 90, 120))
    long_passes = 2
    if rng.randrange(2):
        readback_at = copy_limit + rng.choice((30, 60, 90))
        long_passes = ("if", "x", ">=", 0, take, opener - readback_at, 3, 2)
    passes = ("if", "x", ">", 0, take, opener - copy_limit, long_passes, 1)

    minutes = ("+", opener, ("*", take, "x"))
    per_pass = ("+", ("*", seconds_per_minute, minutes), ("*", open_files, "y"))
    changes = ("if", "y", ">", 0, 1, -slots, ("*", swap, ("-", "y", slots)), 0)
    bill = ("+", ("*", passes, per_pass), changes)

    # Round recorded MB up to the number of cards, including a partial one.
    a = take * mb_per_minute
    b = opener * mb_per_minute + capacity - 1
    return n, a, b, capacity, bill


def direct(n, a, b, d, expr):
    """Schedule the transfers and manual swaps for each shoot in turn."""
    _, transfers, changes = expr
    _, passes, per_pass = transfers
    _, copying, opening = per_pass
    _, seconds_per_minute, duration = copying
    opener, take = duration[1], duration[2][1]
    open_files = opening[1]
    copy_limit = opener - passes[5]
    policy = passes[6]
    readback_at = opener - policy[5] if isinstance(policy, tuple) else None
    slots, swap = -changes[5], changes[6][1]
    opening_mb = b - d + 1

    total = 0
    for x in range(n):
        minutes = opener + take * x
        full, remainder = divmod(opening_mb + a * x, d)
        cards = full + (remainder != 0)
        seconds = minutes * seconds_per_minute + cards * open_files
        total += seconds
        if minutes > copy_limit:
            total += seconds
            if readback_at is not None and minutes >= readback_at:
                total += seconds
        if cards > slots:
            total += (cards - slots) * swap
    return total
