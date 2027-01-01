"""Count matching light cues from two stage clocks with separate offsets.

Long cue intervals can occur in a short preview. A literal observation
window or an omitted keyword can also hide hundreds of ticks from a
decision based only on the values passed by the caller.
"""


def matching(n, a, b, cues, lead, lag):
    return sum(((i + lead) // a) % cues == ((i + lag) // b) % cues for i in range(n))


def preview(interval, offset):
    return sum(((i + offset) // interval) % 4 == ((i + 1) // 3) % 4 for i in range(8))


def full_block(a, b):
    return sum(((i + 2) // a) % 4 == ((i + 1) // b) % 4 for i in range(384))


def with_next_tick(a, b):
    return sum(((i + 2) // a) % 4 == ((i + 1) // b) % 4 for i in range(385))


def differing(delay, /, *, n=1200):
    return sum(((i - delay) // 7) % 5 != ((i + 3) // 4) % 5 for i in range(n))


def cases():
    slow = 10**15
    return [
        (matching, (383, 3, 4, 4, 2, 1), {}),
        (matching, (384, 3, 4, 4, 2, 1), {}),
        (matching, (385, 3, 4, 4, 2, 1), {}),
        (matching, (), dict(a=6, b=9, cues=7, lead=-5, lag=2, n=961)),
        (matching, (2, slow, slow, 3, slow - 1, slow), {}),
        (matching, (True, 2, 3, 5, -2, -1), {}),
        # A zero interval is only read when there is a tick to compare.
        (matching, (0, 0, 3, 4, 1, -2), {}),
        (matching, (1, 0, 3, 4, 1, -2), {}),
        (preview, (slow, slow - 3), {}),
        (preview, (slow,), {"offset": -4}),
        (full_block, (3, 4), {}),
        (with_next_tick, (3, 4), {}),
        (with_next_tick, (1,), {"b": 2}),
        (differing, (2,), {}),
        (differing, (2,), {"n": 384}),
        (differing, (2,), {"n": 385}),
        (differing, (slow,), {"n": -7}),
        (differing, (1,), {"n": 6.0}),
        (differing, (), {"delay": 2, "n": 5}),
    ]
