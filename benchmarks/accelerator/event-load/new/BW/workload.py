"""Count simultaneously displayed text cells in a subtitle review timeline."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Lay out cues in whole source frames and rescale to the reporting clock."""
    if n == 0:
        return horizon, ()
    random = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    speech, translation, sounds = [], [], []
    remaining = n
    frame = 12
    while remaining:
        # At a scene cut, a sound caption can precede the first spoken line.
        if remaining >= 3 and random.randrange(3) == 0:
            sound_end = frame + random.randint(25, 52)
            sounds.append((frame - 8, sound_end, random.randint(8, 24)))
            remaining -= 1

        for _ in range(random.randint(3, 8)):
            cells = random.randint(6, 36) + random.randint(2, 30)
            stop = frame + max(28, cells * 2 + random.randint(-5, 8))
            speech.append((frame, stop, cells))
            remaining -= 1

            if remaining:
                translated = cells + random.randint(-4, 16)
                onset = frame + random.choice((0, 0, 0, 2, 4))
                if translated > 48 and remaining >= 2 and random.randrange(3) != 0:
                    # A page turn ends one cue where the replacement starts.
                    cut = (onset + stop) // 2
                    left = translated // 2 + random.randint(-3, 3)
                    translation.append((onset, cut, left))
                    translation.append((cut, stop, translated - left))
                    remaining -= 2
                else:
                    translation.append((onset, stop, translated))
                    remaining -= 1
            if not remaining:
                break
            frame = stop + random.choice((0, 2, 2, 3, 4, 6))

        if remaining:
            frame += random.randint(30, 110)

    # The last sound description can outlast a short final spoken line.
    length = max(stop, sounds[-1][1] if sounds else 0) + 12
    half = length // 2
    # Export in track order. A shared frame always maps to the same boundary.
    events = tuple(
        ((a * horizon + half) // length, (b * horizon + half) // length, cells)
        for track in (speech, translation, sounds)
        for a, b, cells in track
    )
    return horizon, events


def direct(horizon, events):
    """Build the full sequence of display loads on a short clock."""
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)
    changes = [0] * (horizon + 1)
    for first, after, cells in events:
        changes[first] += cells
        changes[after] -= cells
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
