"""Coalesce queued reductions by sharing scans on both sides of a common record."""

from functools import reduce
from random import Random


_BLOCK = 32
_FULL = (1 << 128) - 1


def _audio(rows, lo, hi):
    peak = energy = 0
    for x in rows[lo:hi]:
        if x < 0:
            x = -x
        if x > peak:
            peak = x
        energy += x * x
    return peak, energy


def _audio_join(a, b):
    return max(a[0], b[0]), a[1] + b[1]


def _jobs(rows, lo, hi):
    duration = finish = 0
    for length, release in rows[lo:hi]:
        if finish < release:
            finish = release
        finish += length
        duration += length
    return duration, finish


def _jobs_join(a, b):
    return a[0] + b[0], max(a[1] + b[0], b[1])


def _paint(rows, lo, hi):
    covered = pixels = 0
    for i in range(hi - 1, lo - 1, -1):
        mask, bits = rows[i]
        pixels |= bits & mask & ~covered
        covered |= mask
        if covered == _FULL:
            break
    return covered, pixels


def _paint_join(a, b):
    return a[0] | b[0], (a[1] & ~b[0]) | b[1]


def _ops(kind):
    if kind == "audio":
        return _audio, _audio_join
    if kind == "jobs":
        return _jobs, _jobs_join
    if kind == "paint":
        return _paint, _paint_join
    raise ValueError(kind)


def direct(payload):
    kind, rows, spans = payload
    scan, _ = _ops(kind)
    return tuple(scan(rows, a, b) if a < b else None for a, b in spans)


def strong(payload):
    """Index complete fixed-size blocks, then handle at most two partial edges."""
    kind, rows, spans = payload
    size = _BLOCK
    if len(rows) < size or sum(b - a for a, b in spans) <= len(rows):
        return direct(payload)
    scan, join = _ops(kind)
    blocks = [scan(rows, i, i + size) for i in range(0, len(rows) - size + 1, size)]
    results = []
    for a, b in spans:
        first, stop = (a + size - 1) // size, b // size
        if first >= stop:
            results.append(scan(rows, a, b) if a < b else None)
            continue
        part = blocks[first] if stop == first + 1 else reduce(join, blocks[first:stop])
        if first * size > a:
            part = join(scan(rows, a, first * size), part)
        if stop * size < b:
            part = join(part, scan(rows, stop * size, b))
        results.append(part)
    return tuple(results)


def _share(rows, spans, ids, answers, scan, join):
    # Sorted starts put the left edge of the intersection last.
    pivot = spans[ids[-1]][0]
    pos = pivot
    for i in sorted(ids, key=lambda k: spans[k][1]):
        end = spans[i][1]
        if end > pos:
            part = scan(rows, pos, end)
            right = part if pos == pivot else join(right, part)
            pos = end
        answers[i] = right

    pos = pivot
    for i in reversed(ids):
        start = spans[i][0]
        if start == pivot:
            continue
        if start < pos:
            part = scan(rows, start, pos)
            left = part if pos == pivot else join(part, left)
            pos = start
        answers[i] = join(left, answers[i])


def optimized(payload):
    """Group overlapping intervals offline. Restore every reply by original index."""
    kind, rows, spans = payload
    if len(spans) < 2 or sum(b - a for a, b in spans) <= len(rows):
        return direct(payload)
    scan, join = _ops(kind)
    answers = [None] * len(spans)
    ids = [i for i, (a, b) in enumerate(spans) if a < b]
    ids.sort(key=spans.__getitem__)
    first = 0
    while first < len(ids):
        i = ids[first]
        start, end = spans[i]
        stop = first + 1
        while stop < len(ids):
            a, b = spans[ids[stop]]
            if a >= end:
                break
            if b < end:
                end = b
            stop += 1
        if stop == first + 1:
            answers[i] = scan(rows, start, end)
        else:
            _share(rows, spans, ids[first:stop], answers, scan, join)
        first = stop
    return tuple(answers)


def label():
    return ("Audio peak and energy for candidate edits around transients",
            "Durations and earliest finishes around a production bottleneck",
            "Preview a monochrome canvas over ranges of brush strokes",
            "Audio waveform bins on several aligned zoom levels")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def mix(items):
        for j in range(len(items) - 1, 0, -1):
            k = draw(j + 1)
            items[j], items[k] = items[k], items[j]
        return tuple(items)

    samples = [draw(8192) - 4096 for _ in range(768)]
    cuts = []
    for base in (0, 384):
        peak = base + 160 + draw(64)
        samples[peak] = 24000 + draw(8000)
        for _ in range(48):
            cuts.append((base + draw(peak - base), peak + 1 + draw(base + 384 - peak)))

    jobs = [(1 + draw(12), 5 * i + draw(150)) for i in range(512)]
    center = 224 + draw(64)
    jobs[center] = (36 + jobs[center][0], jobs[center][1])
    plans = tuple((draw(center), center + 1 + draw(512 - center)) for _ in range(80))

    strokes = []
    for _ in range(384):
        width = 1 + draw(3)
        mask = ((1 << width) - 1) << draw(129 - width)
        strokes.append((mask, mask if draw(2) else 0))
    previews = tuple((draw(192), 193 + draw(192)) for _ in range(96))

    wave = tuple(draw(65536) - 32768 for _ in range(2048))
    bins = [(i, i + w) for w in (32, 64, 128, 256) for i in range(0, 2048, w)]
    return {"first": ("audio", tuple(samples), mix(cuts)),
            "second": ("jobs", tuple(jobs), plans),
            "third": ("paint", tuple(strokes), previews),
            "adverse": ("audio", wave, mix(bins))}
