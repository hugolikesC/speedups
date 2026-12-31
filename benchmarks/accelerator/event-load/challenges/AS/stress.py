"""Order invariance and weight reassignment on shared boundaries."""

from random import Random


def _shuffled(events, seed):
    rows = list(events)
    Random(seed).shuffle(rows)
    return tuple(rows)


def cases():
    """Return eight fixed schedules with analytic load durations."""
    handoff = (
        (1, 5, 7), (1, 5, 7), (1, 5, -9), (3, 8, -8),
        (5, 8, 3), (5, 8, -2), (5, 5, 1_000_000),
        (8, 11, -3), (8, 11, 3), (8, 12, 5), (12, 14, -6),
    )
    # The two runs at load five span [1, 3) and [8, 12).
    hand_answer = ((-7, 3), (-6, 2), (-3, 2), (0, 1), (5, 6))

    # The cross-boundary correction subtracts two on [3, 9).
    # Exchange the equal-length negative records before shuffling.
    split = ((0, 6, 10), (0, 6, -7), (3, 9, -2), (6, 12, -10), (6, 12, 7))
    cancel = ((0, 6, 10), (0, 6, -10), (3, 9, -2), (6, 12, -7), (6, 12, 7))

    h = 10**15
    mid = h // 2 + 1
    banks = (
        ((1, mid, 1_000_000),) * 2304
        + ((1, mid, -1_000_000),) * 37
        + ((mid - 1, mid + 1, 7), (mid - 1, mid + 1, -3))
        + ((mid, mid, -999_999),) * 9
        + ((mid, h - 1, -1_000_000),) * 2200
        + ((mid, h - 1, 1_000_000),) * 29
    )
    # Both sides spend one tick at their ordinary level plus four.
    left, right = 2_267_000_000, -2_171_000_000
    bank_answer = (
        (right, h - mid - 2), (right + 4, 1), (0, 2),
        (left, mid - 2), (left + 4, 1),
    )

    # Each relay contributes five through the whole of its eight ticks.
    relay = ((0, 512, -9),) + tuple(
        (8 * i, 8 * (i + 1), weight)
        for i in range(64) for weight in (i + 10, -i - 5)
    )
    return (
        ("handoff", 14, handoff, hand_answer),
        ("shuffled", 14, _shuffled(handoff, 719), hand_answer),
        ("split", 12, split, ((-5, 3), (-3, 3), (1, 3), (3, 3))),
        ("cancel", 12, _shuffled(cancel, 930), ((-2, 6), (0, 6))),
        ("banks", h, banks, bank_answer),
        ("mixed", h, _shuffled(banks, 87), bank_answer),
        ("relay", 512, _shuffled(relay, 164), ((-4, 512),)),
        ("instant", 0, ((0, 0, -2), (0, 0, 5), (0, 0, -2)), ()),
    )
