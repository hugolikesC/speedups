"""Track the left edge of an opacity mask as an artist retouches a scanline."""

from random import Random


def label():
    return ("Retouch the edges of strokes in a stencil mask",
            "Adjust a soft shadow that fades below the trim threshold")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Five-pixel brush passes along both edges of each stencil stroke.
    row = [0] * 256
    left = 18 + pick(18)
    edges = []
    while left + 24 <= len(row):
        width = 10 + pick(15)
        ramp = 2 + pick(4)
        ink = 185 + pick(71)
        for j in range(width):
            row[left + j] = ink * min(j + 1, width - j, ramp) // ramp
        edges.extend((left, left + width - 1))
        left += width + 18 + pick(30)
    original = tuple(row)
    brush = []
    for center in edges + edges[::-1]:
        amount = (60 + pick(101)) * (1 if pick(2) else -1)
        for offset in range(-2, 3):
            i = center + offset
            if i < len(row):
                change = amount * (3 - abs(offset)) // 3
                row[i] = min(255, max(0, row[i] + change))
                brush.append((i, row[i]))

    # Preview opacity settings on an isolated nine-pixel shadow profile.
    center = 28 + pick(32)
    shadow = [0] * 80
    peak = 94 + pick(26)
    for d in range(-4, 5):
        shadow[center + d] = peak * (5 - abs(d)) // 5
    changes = []
    for _ in range(3):
        for peak in (160 + pick(36), 80 + pick(40)):
            for d in range(-4, 5):
                changes.append((center + d, peak * (5 - abs(d)) // 5))

    return {
        "ordinary": ("quota", 3 * 127, original, tuple(brush)),
        "adverse": ("quota", 3 * 127, tuple(shadow), tuple(changes)),
    }


def _seek(a, start, stop, limit):
    for j in range(start, stop):
        if a[j] + a[j + 1] + a[j + 2] > limit:
            return j
    return stop


def special(payload):
    """Maintain just the winner for a fixed three-sample sum threshold."""
    kind, limit, initial, writes = payload
    if kind != "quota":
        raise ValueError(kind)
    a = list(initial)
    stop = max(0, len(a) - 2)
    hit = _seek(a, 0, stop, limit)
    answers = [hit if hit < stop else -1]
    for i, value in writes:
        old = a[i]
        a[i] = value
        if value > old and i < hit + 2:
            # An increase can only create a new earlier winner. Check
            # affected starts in order, and skip any at or after hit.
            remaining = limit - value
            if i >= 2 and a[i - 2] + a[i - 1] > remaining:
                hit = i - 2
            elif 0 < i <= hit and a[i - 1] + a[i + 1] > remaining:
                hit = i - 1
            elif i < hit and a[i + 1] + a[i + 2] > remaining:
                hit = i
        elif value < old and hit < stop and hit <= i < hit + 3:
            # A decrease can only destroy matches. Search farther only
            # when the old winner itself stops qualifying.
            if a[hit] + a[hit + 1] + a[hit + 2] <= limit:
                hit = _seek(a, hit + 1, stop, limit)
        answers.append(hit if hit < stop else -1)
    return tuple(answers)
