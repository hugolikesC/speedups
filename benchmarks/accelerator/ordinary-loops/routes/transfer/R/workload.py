"""Count simultaneous triggers from two cameras filming a conveyor.

Only exposures at the same controller tick can form a paired view. A tick
is one tenth of a second. Both cameras stop at the end of the same recording
window, but they arm independently and the side camera can cycle more slowly.
"""

from random import Random


def _first_trigger(rng, stop, interval, required):
    # Leave room for the last required exposure before the exclusive stop.
    latest = stop - 1 - (required - 1) * interval
    return rng.randint(0, min(12, latest))


def generate(seed, n):
    rng = Random(seed)
    # The window spans n overhead periods. For very long recordings,
    # unit spacing keeps the shared endpoint equal to n itself.
    cap = max(1, min(10, 10**7 // max(1, n)))
    top_gap = rng.randint(min(4, cap), cap)
    side_gap = top_gap + rng.randint(0, top_gap // 4)
    stop = n * top_gap

    # Before any arming delay, the slower camera can fit at least 4n/5
    # exposures. Allow each camera to retain at least 3n/4.
    required = (3 * n + 3) // 4
    top_start = _first_trigger(rng, stop, top_gap, required)
    side_start = _first_trigger(rng, stop, side_gap, required)
    return top_start, stop, top_gap, side_start, stop, side_gap


def total(top_start, top_stop, top_gap, side_start, side_stop, side_gap):
    overhead = range(top_start, top_stop, top_gap)
    side = range(side_start, side_stop, side_gap)
    pairs = 0
    for tick in side:
        if tick in overhead:
            pairs += 1
    return pairs


def check(top_start, top_stop, top_gap, side_start, side_stop, side_gap):
    # Merge the two chronological streams, advancing the earlier trigger.
    top, side = top_start, side_start
    pairs = 0
    while top < top_stop and side < side_stop:
        if top == side:
            pairs += 1
            top += top_gap
            side += side_gap
        elif top < side:
            top += top_gap
        else:
            side += side_gap
    return pairs
