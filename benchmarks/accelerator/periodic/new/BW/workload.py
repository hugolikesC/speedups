"""Closed clearances on a twin-lane carton packing belt."""

from itertools import cycle, islice
from random import Random


def _placement(left, feed, length):
    mark = (1, 0, 0, 0, 0, feed)
    end = (1, 0, 0, 0, 0, feed + length)
    if left:
        return (mark, end, (0, 0, 1, 0, 0, 0),
                (1, -1, 0, 1, 0, feed), (0, 0, 0, 0, 1, 0))
    return (mark, (0, 1, 0, 0, 0, 0), end,
            (0, 0, 0, 1, 0, 0), (1, 0, -1, 0, 1, feed))


def generate(seed, ticks):
    rng = Random(seed)
    mark = rng.randint(5000, 50000)
    state = (mark, mark - rng.randint(10, 350), mark - rng.randint(10, 350),
             rng.randint(0, mark // 2), rng.randint(0, mark // 2))

    lanes = [0] * rng.randint(2, 5) + [1] * rng.randint(2, 5)
    rng.shuffle(lanes)
    lengths = [rng.randrange(100, 301, 20) for _ in lanes]
    half = max(lengths) // 2
    steps = []
    for i, lane in enumerate(lanes):
        # Include the last-to-first transition of the repeating recipe.
        # Returning to a lane after a switch takes at least two switches.
        pitch = lengths[i - 1] if lane == lanes[i - 1] else half
        feed = pitch + rng.randint(8, 30)
        steps.append(_placement(lane == 0, feed, lengths[i]))
    return state, tuple(steps), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    mark, left_end, right_end, left_gaps, right_gaps = state
    # Only the active lane has a nonzero end offset. Extract each recipe
    # entry on its first visit, then reuse the small sequence of triples.
    plan = ((step[0][5], step[1][0], step[1][5] + step[2][5] - step[0][5])
            for step in schedule)
    for feed, left, length in islice(cycle(plan), ticks):
        mark += feed
        if left:
            left_gaps += mark - left_end
            left_end = mark + length
        else:
            right_gaps += mark - right_end
            right_end = mark + length
    return mark, left_end, right_end, left_gaps, right_gaps
