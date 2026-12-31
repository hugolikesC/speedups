"""Transfer accounting for two alternating battery inspection lanes."""

from random import Random


def _stroke(left, cells):
    right = 1 - left
    # Six carrier buffers, the cumulative moves and the released cell count.
    return (
        (0, 0, 0, 0, 0, 1, 0, 0, 0),
        (left, right, 0, 0, 0, 0, 0, 0, 0),
        (right, 0, left, 0, 0, 0, 0, 0, 0),
        (0, left, right, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 0, 0, 0, 0),
        (1, left, right, 1, 1, 1, 1, 0, 0),
        (0, 0, 0, 0, cells, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    draw = Random(seed).getrandbits
    cells = (6, 8, 12, 16)[draw(2)]
    first = draw(1)
    inventory = tuple(1 + draw(4) for _ in range(6))
    state = inventory + (10000 + draw(16), cells * (1000 + draw(13)))
    schedule = (_stroke(first, cells), _stroke(1 - first, cells))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    if ticks == 0:
        return state
    feed, a, b, scan, release, empty, moves, output = state
    left_first = schedule[0][1][0]
    cells = schedule[0][7][4]
    if not left_first:
        a, b = b, a
    carriers = feed + a + b + scan + release + empty
    pairs, extra = divmod(ticks, 2)
    for _ in range(pairs):
        # On each pulse all carriers except those in the idle lane move.
        moves += carriers - b
        output += cells * release
        feed, a, scan, release, empty = empty, feed, a, scan, release

        moves += carriers - a
        output += cells * release
        feed, b, scan, release, empty = empty, feed, b, scan, release
    if extra:
        moves += carriers - b
        output += cells * release
        feed, a, scan, release, empty = empty, feed, a, scan, release
    if not left_first:
        a, b = b, a
    return feed, a, b, scan, release, empty, moves, output
