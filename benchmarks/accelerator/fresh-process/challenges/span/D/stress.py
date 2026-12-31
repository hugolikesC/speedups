"""Half-open windows across the last few blocks of an integer array."""


def _windows(n):
    if n <= 9:
        for r in range(n, -1, -1):
            for l in range(r + 1):
                yield (l, r)
        yield (0, n)
        return

    yield from ((0, n), (n - 1, n), (0, 0), (n, n), (0, 1), (1, n), (n - 1, n - 1))
    # Each cut leaves a tail just below, at, or above a power of two.
    tails = (1, 2) + tuple(
        width + delta
        for width in (4, 8, 16, 32, 64, 128, 256, 512, 1024)
        for delta in (-1, 0, 1)
    )
    for tail in tails:
        if tail >= n:
            break
        cut = n - tail
        yield from (
            (0, cut), (cut, n),
            (cut - 1, cut), (cut, cut + 1), (cut - 1, cut + 1),
            (cut, cut), (1, cut), (cut // 2, n),
        )
    yield (0, n)


def _arrays():
    low, high = -(1 << 31), (1 << 31) - 1
    yield "empty", ()
    yield "single_min", (low,)
    yield "single_max", (high,)
    yield "opposites", (high, low)
    yield "mixed_nine", (3, -1, 0, 4, -3, 7, -2, high, low)
    yield "short_31", (high,) * 31
    yield "aligned_32", (low,) * 32
    yield "spill_33", (low,) * 32 + (high,)
    yield "spill_257", (high, low) * 128 + (0,)
    negative = tuple(-1_000_000_000 - i for i in range(2047))
    yield "spill_2049", negative + (-1, low)
    positive = tuple(1_000_000_000 + i for i in range(4093)) + (1, high)
    yield "short_4095", positive
    yield "aligned_4096", positive + (low,)


def cases():
    for label, values in _arrays():
        yield label, values, tuple(_windows(len(values)))
