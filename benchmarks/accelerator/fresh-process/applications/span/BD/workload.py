"""Signed sample levels and selection windows from a waveform editor."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("expected a nonempty recording and nonnegative query count")
    rng = Random(seed)
    values = []
    level = 0
    while len(values) < n:
        duration = min(n - len(values), rng.randint(48, 384))
        gain = rng.choice((0, 256, 2048, 8192, 32768, 65536, 131072, 262144))
        for _ in range(duration):
            level = (3 * level + rng.randrange(-32768, 32768)) // 4
            sample = min(2147483647, max(-2147483648, level * gain))
            values.append(sample)

    requests = []
    while len(requests) < q:
        width = min(1 << rng.randint(3, 11), max(1, n // 4))
        step = max(1, width // 8)
        start = rng.randint(0, n - width)
        count = min(q - len(requests), rng.randint(12, 28))
        for _ in range(count):
            # A collapsed selection or a single sample can replace a window.
            mode = rng.randrange(24)
            length = mode if mode < 2 else width
            requests.append((start, start + length))
            start = min(n - width, max(0, start + rng.randint(-step, step)))
        if len(requests) < q:
            requests.append((0, n))
    return tuple(values), tuple(requests)
