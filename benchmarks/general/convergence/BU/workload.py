"""Temporal smoothing of grayscale preview pixels in independently updated tiles."""

from random import Random


_LABEL = "Grayscale preview smoothing"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    table = tuple(bytes((old + sample + 1) // 2 for old in range(256))
                  for sample in range(256))
    # Stratify the starting tones, including both ends of the gray scale.
    levels = (0, 1) + tuple((255 * i + 63) // 127 for i in range(2, 126)) + (254, 255)
    bands = ((0, 63), (96, 415), (420, 799), (850, 1599))
    histories = []
    for tile in range(16):
        ramp = levels[tile::16]
        low, high = bands[tile % 4]
        remaining = low + pick(high - low + 1)
        pixels = [bytearray() for _ in ramp]
        while remaining:
            # One short sequence at a given pan position and exposure.
            burst = min(remaining, 1 + pick(24))
            shift = pick(8)
            exposure = pick(17) - 8
            for x, samples in enumerate(pixels):
                shade = ramp[(x + shift) % 8] + exposure
                for _ in range(burst):
                    sample = shade + pick(5) - 2
                    samples.append(min(255, max(0, sample)))
            remaining -= burst
        histories.extend((gray, bytes(samples)) for gray, samples in zip(ramp, pixels))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Evaluate the rounded half blend exactly, including its rounding carry."""
    answers = []
    for initial, events in histories:
        n = len(events)
        if n <= 8:
            value = initial
            for sample in events:
                value = table[sample][value]
            answers.append(value)
            continue

        # Eight blends map an incoming byte x to (x + offset) // 256.
        offset = (255 + events[-8] + 2 * events[-7] + 4 * events[-6]
                  + 8 * events[-5] + 16 * events[-4] + 32 * events[-3]
                  + 64 * events[-2] + 128 * events[-1])
        lower = offset >> 8
        needed = 256 - (offset & 255)

        # Pull the condition x >= needed back through earlier blends.
        i = n - 8
        while i and 0 < needed < 256:
            i -= 1
            needed = 2 * needed - events[i] - 1
        answers.append(lower + (initial >= needed))
    return tuple(answers)
