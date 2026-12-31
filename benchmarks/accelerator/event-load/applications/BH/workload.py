"""Time spent at each programmed stage lighting demand, in nominal watts."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid cue count or timeline length")
    if n == 0:
        return horizon, ()

    state = seed & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    # Two alternating front banks can overlap across a scene change.
    front = (80 + 40 * draw(4), 80 + 40 * draw(4))
    rim = 60 + 20 * draw(5)
    spot = 250 + 50 * draw(6)
    accent = 50 + 10 * draw(8)
    tracks = ([], [], [], [])
    start = 2 + draw(5)
    bank = 0
    remaining = n
    while remaining:
        length = 8 * (6 + draw(15))
        end = start + length
        wash = front[bank] * (6 + 2 * draw(8))
        focus = start + length // 4 + draw(length // 4)
        release = focus + 4 + draw(length // 8)
        reduction = wash * (1 + draw(3)) // 4
        cues = [
            (0, start, end, wash),
            (1, start + 4, end - 4, rim * (3 + draw(8))),
            (0, focus, release, -reduction),
            (2, focus, release, spot * (1 + draw(2))),
        ]
        # Some scenes end with a short sequence of alternating accent lamps.
        pulses = draw(7)
        size = accent * (2 + 2 * draw(4))
        for pulse in range(pulses):
            at = end - 2 * (pulses - pulse)
            cues.append((3, at, at + 1, size))
        for track, left, right, watts in cues[:remaining]:
            tracks[track].append((left, right, watts))
        remaining -= min(remaining, len(cues))
        bank = 1 - bank
        start = end + (-4, -2, -1, 0, 0, 0, 2, 4, 8)[draw(9)]

    # The console exports by track. Round all cue boundaries on one clock,
    # including the dark lead-in and the final blackout.
    span = end + 2 + draw(6)
    half = span // 2
    events = tuple(
        ((a * horizon + half) // span, (b * horizon + half) // span, watts)
        for track in tracks
        for a, b, watts in track
    )
    return horizon, events


def direct(horizon, events):
    """Use a dense difference array for short shows only."""
    changes = [0] * (horizon + 1)
    for a, b, watts in events:
        changes[a] += watts
        changes[b] -= watts
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
