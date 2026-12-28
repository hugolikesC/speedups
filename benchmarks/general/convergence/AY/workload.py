"""Compute the incoming blur value at the left edge of a raster crop."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    table = tuple(bytes((old + pixel + 1) // 2 for old in range(256))
                  for pixel in range(256))

    # Some crop boundaries are close to a saved filter state. Others need
    # a prefix of a wide row, starting at the edge of the image.
    lengths = [pick(16) for _ in range(48)]
    lengths.extend(2048 + pick(4097) for _ in range(16))
    for i in range(len(lengths) - 1, 0, -1):
        j = pick(i + 1)
        lengths[i], lengths[j] = lengths[j], lengths[i]

    rows = []
    for length in lengths:
        background = pick(10)
        initial = 255 if background < 6 else 0 if background < 8 else pick(256)
        pixels = bytearray()
        tone = initial
        while len(pixels) < length:
            # Background gaps, flat shapes, narrow strokes and shaded ramps.
            kind = pick(10)
            target = initial if kind < 3 else pick(256)
            width = 1 + pick(6) if kind == 6 else 8 + pick(89)
            take = min(width, length - len(pixels))
            if kind < 7:
                pixels.extend(bytes((target,)) * take)
            else:
                delta = target - tone
                pixels.extend(tone + (j * delta + width // 2) // width
                              for j in range(1, take + 1))
            tone = target
        rows.append((initial, bytes(pixels)))
    return {"Horizontal blur at raster crop boundaries": (table, tuple(rows))}


def special(label, table, histories):
    """Evaluate exact rounded averages, resolving only the unknown carry."""
    answers = []
    for initial, pixels in histories:
        n = len(pixels)
        if n <= 8:
            value = initial
            for sample in pixels:
                value = table[sample][value]
            answers.append(value)
            continue

        # If x enters the last eight steps, their output is (bias + x) // 256.
        bias = (255 + pixels[-8] + 2 * pixels[-7] + 4 * pixels[-6]
                + 8 * pixels[-5] + 16 * pixels[-4] + 32 * pixels[-3]
                + 64 * pixels[-2] + 128 * pixels[-1])
        limit = 255 - (bias & 255)
        i = n - 8
        # The extra unit is present exactly when the earlier value exceeds
        # limit. Pull that strict inequality back through one pixel at a time.
        while i and 0 <= limit < 255:
            i -= 1
            sample = pixels[i]
            if sample != limit:
                limit = 2 * limit - sample
            else:
                # A run equal to the threshold leaves the inequality unchanged.
                if i >= 32 and pixels[i - 1] == sample:
                    block = bytes((sample,)) * 32
                    while pixels.endswith(block, 0, i):
                        i -= 32
                while i and pixels[i - 1] == sample:
                    i -= 1
        answers.append((bias >> 8) + (initial > limit))
    return tuple(answers)
