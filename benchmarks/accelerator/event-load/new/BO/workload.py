"""Time at each combined gain setting on a cinema ambience bus."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    rng = Random(seed)
    draw = rng.randrange
    edits = []
    start = 48  # Two seconds of neutral lead-in at 24 frames per second.
    while len(edits) < n:
        cut = start + 24 * draw(15, 52)
        trim = rng.choice((-20, -15, -10, -5, 5, 10, 15))
        edits.append((start, cut, trim))

        # A mixer first marks short details to bring forward, then records
        # the dialogue automation separately. The two passes can overlap.
        if len(edits) < n and draw(5):
            detail = draw(start, cut - 48)
            edits.append((detail, detail + draw(8, 49), draw(5, 21)))

        line = start + draw(16, 95)
        while line < cut - 24 and len(edits) < n:
            end = min(cut, line + draw(25, 129))
            outer = draw(8, 21)
            edits.append((line - 6, min(cut, end + 9), -outer))
            if len(edits) < n:
                # Extra reduction while the words are actually spoken.
                edits.append((line, end, -draw(12, 36)))
            line = end + draw(7, 82)

        # Some scene breaks leave a gap with no active automation.
        start = cut + (draw(12, 73) if draw(5) == 0 else 0)

    if not edits:
        return horizon, ()
    frames = cut + 24
    half = frames // 2
    records = tuple(((a * horizon + half) // frames,
                     (b * horizon + half) // frames, gain)
                    for a, b, gain in edits)
    return horizon, records


def direct(horizon, events):
    delta = [0] * (horizon + 1)
    for start, stop, gain in events:
        delta[start] += gain
        delta[stop] -= gain
    delta.pop()
    return tuple(sorted(Counter(accumulate(delta)).items()))
