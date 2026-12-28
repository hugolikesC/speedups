"""Gather a registration stripe profile from aligned grayscale exposures."""

from operator import itemgetter
from random import Random


def label():
    return ("Read a straight printed stripe under four lighting conditions",
            "Follow a wandering stripe across four aligned inspections")


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def capture(wandering):
        width = 32 + pick(9)
        height = 384 + pick(129)
        x = width // 2 + pick(7) - 3
        path = []
        for _ in range(height):
            if wandering and pick(5) == 0:
                x += 1 if pick(2) else -1
                x = min(width - 3, max(2, x))
            path.append(x)
        indices = tuple(y * width + col for y, col in enumerate(path))

        frames = []
        for exposure in range(4):
            background = 39000 + exposure * 4000 + pick(1000)
            ink = 17000 + pick(8000)
            slope = pick(51) - 25
            # Generate complete scan lines, including the adjacent paper.
            templates = {}
            strips = []
            for col in path:
                flicker = pick(12)
                key = (col, flicker)
                if key not in templates:
                    level = background + 90 * flicker
                    pixels = []
                    for i in range(width):
                        shade = ink if i == col else ink // 3 if abs(i - col) == 1 else 0
                        pixels.append((level + i * slope - shade).to_bytes(2, "little"))
                    templates[key] = b"".join(pixels)
                strips.append(templates[key])
            frames.append(b"".join(strips))
        return "mesh", 2, 2, indices, tuple(frames)

    return {"ordinary": capture(False), "adverse": capture(True)}


def special(payload):
    """Take the first width bytes of each indexed record in every frame."""
    _, width, pitch, indices, frames = payload
    count = len(indices)
    if not count:
        return (b"",) * len(frames)
    first = indices[0]
    start = first * pitch
    if count == 1:
        return tuple(frame[start:start + width] for frame in frames)

    step = indices[1] - first
    if not step:
        if indices == (first,) * count:
            return tuple(frame[start:start + width] * count for frame in frames)
    elif (indices[-1] == first + step * (count - 1)
          and indices == tuple(range(first, first + count * step, step))):
        stride = step * pitch
        if stride == width:
            stop = start + count * width
            return tuple(frame[start:stop] for frame in frames)
        # Gather byte lanes separately, then interleave them in output order.
        results = []
        for frame in frames:
            out = bytearray(count * width)
            for lane in range(width):
                a = start + lane
                b = a + count * stride
                out[lane::width] = frame[a:b if b >= 0 else None:stride]
            results.append(bytes(out))
        return tuple(results)

    if width == 2:
        # Both bytes of each pixel, in output order. Reuse these offsets
        # across the aligned exposures, even for a non-monotone path.
        offsets = []
        for index in indices:
            a = index * pitch
            offsets.append(a)
            offsets.append(a + 1)
        pick = itemgetter(*offsets)
        return tuple(bytes(pick(frame)) for frame in frames)
    if width == 1:
        pick = itemgetter(*(i * pitch for i in indices))
        return tuple(bytes(pick(frame)) for frame in frames)
    spans = tuple((i * pitch, i * pitch + width) for i in indices)
    return tuple(b"".join(frame[a:b] for a, b in spans) for frame in frames)
