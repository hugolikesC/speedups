"""Synthetic film grading selections over a sequence of preview frames."""

from random import Random


_FPS = 24
_PIXELS = 160 * 90
_BANDS = ((0, 256), (256, 768), (768, 1024))


def _shots(rng, n):
    first = 0
    while first < n:
        # A scene shares lighting, contrast and editing rhythm across shots.
        light = rng.randrange(150, 851)
        contrast = rng.randrange(180, 441)
        beat = rng.randrange(_FPS, 4 * _FPS + 1)
        for _ in range(rng.randrange(3, 9)):
            duration = beat * rng.randrange(1, 5)
            end = min(n, first + duration)
            start = light + rng.randrange(-100, 101)
            drift = rng.randrange(-96, 97)
            spread = contrast + rng.randrange(-48, 49)
            yield first, end, start, drift, spread, duration
            first = end
            if first == n:
                return


def _frames(rng, shots):
    for first, end, start, drift, spread, duration in shots:
        wobble = 0
        for offset in range(end - first):
            wobble = (7 * wobble + rng.randrange(-28, 29) + 4) // 8
            center = start + drift * offset // duration + wobble
            radius = spread + rng.randrange(-10, 11)
            # Uniform integer luma levels before clipping to ten bits.
            levels = 2 * radius + 1
            saturated = min(levels, max(0, center + radius - 1023 + 1))
            yield min(1023, max(0, center)), _PIXELS * saturated // levels


def _selection(rng, rows, shots):
    index = rng.randrange(len(shots))
    left, right = shots[index][:2]
    scope = rng.randrange(16)
    if 8 <= scope < 12:
        last = min(len(shots) - 1, index + rng.randrange(1, 6))
        right = shots[last][1]
    elif 12 <= scope < 15:
        frame = rng.randrange(left, right)
        left = max(left, frame - _FPS)
        right = min(right, frame + _FPS + 1)
    elif scope == 15:
        left, right = 0, len(rows)

    if rng.randrange(2):
        lo, hi = rng.choice(_BANDS)
    else:
        level = rows[rng.randrange(left, right)][0]
        margin = rng.choice((16, 32, 64, 128))
        lo, hi = max(0, level - margin), min(1024, level + margin + 1)
    return left, right, lo, hi


def _requests(rng, rows, shots, q):
    selection = None
    for _ in range(q):
        if selection is None or rng.randrange(4):
            selection = _selection(rng, rows, shots)
        else:
            # A slider drag changes one handle and keeps the timeline selection.
            left, right, lo, hi = selection
            step = rng.choice((-64, -16, 16, 64))
            if rng.randrange(2):
                lo = min(1024, max(0, lo + step))
            else:
                hi = min(1024, max(0, hi + step))
            selection = left, right, lo, hi
        yield selection


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one frame and a nonnegative request count")
    rng = Random(seed)
    shots = tuple(_shots(rng, n))
    rows = tuple(_frames(rng, shots))
    return rows, tuple(_requests(rng, rows, shots, q))
