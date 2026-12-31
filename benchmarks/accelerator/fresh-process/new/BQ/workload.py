"""Synthetic concert mix review from a twenty-frame-per-second meter."""

from itertools import islice
from random import Random


def _cues(rng, n):
    start = 0
    while start < n:
        beat = rng.randrange(8, 16)
        trim = rng.randrange(-20, 16)
        verse = rng.choice((8, 12, 16))
        chorus = rng.choice((8, 12, 16))
        lift = rng.randrange(15, 36)
        # Each section has a length in four-beat bars and a level offset.
        for bars, offset in (
            (4, -45), (verse, -10), (chorus, lift), (verse, -10),
            (chorus, lift), (8, -35), (chorus, lift + 5),
        ):
            stop = min(n, start + bars * 4 * beat)
            yield start, stop, beat, trim + offset
            start = stop
            if start == n:
                return
        # A zero beat length denotes unmetered applause.
        stop = min(n, start + 20 * rng.randrange(6, 23))
        yield start, stop, 0, trim + 5
        start = stop


def _readings(rng, cues):
    level = cues[0][3]
    for start, stop, beat, base in cues:
        for frame in range(stop - start):
            if beat:
                strength = 12 if frame // beat % 4 == 0 else 7
                target = base + strength * max(0, 3 - frame % beat)
            else:
                target = base - min(100, frame // 2)
            # Smooth the noisy target, including across cue boundaries.
            level = (3 * level + target + rng.randrange(-12, 13) + 2) // 4
            yield level


def _reviews(rng, n, cues):
    while True:
        start, stop, _, _ = rng.choice(cues)
        if rng.randrange(4) == 0:
            yield start, stop
        cursor = start if rng.randrange(3) == 0 else rng.randrange(start, stop)
        lookback = rng.choice((8, 60, 200, 600))
        for _ in range(rng.randrange(5, 26)):
            yield max(0, cursor + 1 - lookback), cursor + 1
            cursor += 5
            if cursor >= n:
                break


def generate(seed, n, q):
    """Return signed tenths of a decibel from target and half-open ranges."""
    if n < 1 or q < 0:
        raise ValueError("Expected at least one frame and a nonnegative request count")
    # Separate streams keep earlier readings stable when a recording grows.
    rng = Random(seed)
    cues = tuple(_cues(Random(rng.getrandbits(64)), n))
    values = tuple(_readings(Random(rng.getrandbits(64)), cues))
    requests = tuple(islice(_reviews(rng, n, cues), q))
    return values, requests
