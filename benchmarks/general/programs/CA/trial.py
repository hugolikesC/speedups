"""Share exact subranges among ordered requests on one immutable snapshot."""

from html import escape
from random import Random


def label():
    return ("Replay displacement vectors in overlapping motion clips",
            "Escape lines for overlapping HTML document previews",
            "Convert overlapping RGB image strips to grayscale",
            "Audit short disjoint track clips in arbitrary order")


def _pixel(rgb):
    r, g, b = rgb
    return (77 * r + 150 * g + 29 * b) >> 8


def _operation(kind, data):
    # The scalar and bulk versions apply exactly the same cell transform.
    if kind == 'track':
        def cell(i):
            x, y = data[i]
            u, v = data[i + 1]
            return u - x, v - y

        def render(lo, hi):
            return tuple(map(cell, range(lo, hi)))

        return cell, tuple, render

    transform, pack = (escape, tuple) if kind == 'html' else (_pixel, bytes)

    def cell(i):
        return transform(data[i])

    def render(lo, hi):
        return pack(map(transform, data[lo:hi]))

    return cell, pack, render


def direct(payload):
    kind, data, requests = payload
    render = _operation(kind, data)[2]
    return tuple(render(lo, hi) for lo, hi in requests)


def strong(payload):
    """Online direct-index memoization with a reserved empty sentinel."""
    kind, data, requests = payload
    cell, pack, _ = _operation(kind, data)
    memo = [None] * len(data)
    result = []
    for lo, hi in requests:
        for i in range(lo, hi):
            if memo[i] is None:
                memo[i] = cell(i)
        result.append(pack(memo[lo:hi]))
    return tuple(result)


def _share(requests):
    # Decline a full sort when a small prefix shows no overlapping work.
    end = 0
    for lo, hi in sorted(requests[:8]):
        if lo < end and lo < hi:
            return True
        if hi > end:
            end = hi
    return False


def optimized(payload):
    """Defer the work, sharing one materialized span per connected group."""
    kind, data, requests = payload
    render = _operation(kind, data)[2]
    n = len(requests)
    if n < 2 or not _share(requests):
        return tuple(render(a, b) for a, b in requests)
    result = [None] * n
    # Bound the pending indices. No dependency on a previous batch.
    for base in range(0, n, 256):
        order = sorted(range(base, min(base + 256, n)), key=requests.__getitem__)
        j = 0
        while j < len(order):
            start = j
            lo, hi = requests[order[j]]
            j += 1
            while j < len(order):
                a, b = requests[order[j]]
                if a > hi:
                    break
                if b > hi:
                    hi = b
                j += 1
            block = render(lo, hi)
            if j == start + 1:
                result[order[start]] = block
            else:
                for k in order[start:j]:
                    a, b = requests[k]
                    result[k] = block[a - lo:b - lo]
    return tuple(result)


def cases(seed):
    draw = Random(seed).random

    def pick(upper):
        return int(draw() * upper)

    def track(n):
        points = [(0, 0)]
        x = y = 0
        for _ in range(n):
            x += pick(19) - 9
            y += pick(17) - 8
            points.append((x, y))
        return tuple(points)

    def views(n, count, focal_points, width):
        # Different crop boundaries around interleaved points of interest.
        centers = [width + pick(n - 2 * width) for _ in range(focal_points)]
        spans = []
        for _ in range(count):
            center = centers[pick(focal_points)]
            left = width // 2 + pick(width // 3)
            right = width // 2 + pick(width // 3)
            spans.append((center - left, center + right))
        return tuple(spans)

    path = track(4096)
    clips = views(4096, 80, 2, 56)
    words = ('oak & pine', 'top < bottom', 'chapter "A"', "an artist's sketch")
    lines = tuple(f"{i} {words[pick(4)]} / {pick(1000)}" for i in range(2048))
    excerpts = views(len(lines), 88, 3, 32)
    pixels = tuple((pick(256), pick(256), pick(256)) for _ in range(3072))
    strips = views(len(pixels), 64, 2, 72)

    other = track(4096)
    audit = []
    for base in range(0, 4096, 16):
        lo = base + pick(5)
        audit.append((lo, lo + 4 + pick(9)))
    for i in range(len(audit) - 1, 0, -1):
        j = pick(i + 1)
        audit[i], audit[j] = audit[j], audit[i]
    return {'first': ('track', path, clips), 'second': ('html', lines, excerpts),
            'third': ('rgb', pixels, strips), 'adverse': ('track', other, tuple(audit))}
