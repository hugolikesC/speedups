"""Synthetic tide gauge records and requests from an archive viewer."""

from random import Random


def _wave(minutes, period, amplitude):
    # Two parabolic arcs per cycle keep the waveform entirely integer based.
    half, phase = divmod(2 * (minutes % period), period)
    height = 4 * amplitude * phase * (period - phase) // (period * period)
    return -height if half else height


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected n >= 1 and q >= 0")
    rng = Random(seed)
    main = rng.randrange(500, 1801)
    waves = (
        (745, main, rng.randrange(745)),
        (720, rng.randrange(main // 4, main // 2 + 1), rng.randrange(720)),
        (1440, rng.randrange(70, 391), rng.randrange(1440)),
    )

    heights = []
    target = rng.randrange(-180, 181)
    for i in range(n):
        tick = i % 24
        if tick == 0:
            previous, target = target, rng.randrange(-180, 181)
        offset = previous + (target - previous) * tick // 24
        tide = sum(_wave(15 * i + shift, period, amplitude)
                   for period, amplitude, shift in waves)
        heights.append(tide + offset + rng.randrange(-8, 9))

    requests = []
    while len(requests) < q:
        end = rng.randrange(1, n + 1)
        step = rng.choice((4, 24, 96))
        for _ in range(rng.randrange(1, 9)):
            for width in (24, 100, 1344):
                requests.append((max(0, end - width), end))
            end -= step
            if end <= 0 or len(requests) >= q:
                break
    return tuple(heights), tuple(requests[:q])
