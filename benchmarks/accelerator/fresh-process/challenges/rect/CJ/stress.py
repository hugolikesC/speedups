"""Range counts and weight sums across partial blocks and sparse key gaps."""

_LOW = -(1 << 31)
_HIGH = (1 << 31) - 1


def _key(rank, width):
    if rank == 0:
        return _LOW
    if rank == width - 1:
        return _HIGH
    return (2 * rank + 1 - width) * 65537


def _queries(n, width, rounds):
    # Only the final row has key zero. Its neighbors in key space are absent.
    yield 0, n, _LOW, _HIGH
    yield n - 1, n, 0, 1
    yield 0, n - 1, 0, 1
    yield 1, n, -1, 0
    yield n, n, _LOW, _HIGH
    yield 0, n, _HIGH, _LOW
    yield 1, n, 0, 0
    yield 0, n, 0, 1
    yield 0, n, _LOW, _LOW + 1
    yield 0, n, _HIGH - 1, _HIGH

    for j in range(rounds):
        # Split at the last complete block for several possible block sizes.
        block = 1 << (1 + j % (n.bit_length() - 1))
        seam = n - n % block
        if j % 5 == 0:
            left, right = seam - 1, seam + 1
        else:
            left = 1 + (29 * j) % (seam // 2)
            right = n - (1 if j % 3 == 1 else 0)

        rank = 1 + (43 * j) % (width - 2)
        low = _key(rank // 2, width)
        high = _key((rank + width) // 2, width)
        cut = _key(rank, width) + j % 3 - 1

        # Each of the two partitions must reconstruct the whole rectangle.
        yield left, right, low, high
        yield seam, right, low, high
        yield left, seam, low, high
        yield left, right, cut, high
        yield left, right, low, cut


def _batch(label, n, width, rounds, clustered):
    weights = (_LOW, _LOW, 19, _HIGH, 0, _HIGH, _HIGH)

    def record(i):
        if i == n - 1:
            return 0, _LOW
        rank = i * width // (n - 1) if clustered else (37 * i + 19) % width
        return _key(rank, width), weights[i % len(weights)]

    rows = tuple(record(i) for i in range(n))
    return label, rows, tuple(_queries(n, width, rounds))


def cases():
    """Yield twelve deterministic batches of half-open rectangle requests."""
    yield "vacant", (), ((0, 0, _LOW, _HIGH), (0, 0, _HIGH, _LOW))
    yield "ceiling", ((_HIGH, _LOW),), (
        (0, 1, _LOW, _HIGH),
        (0, 1, _HIGH - 1, _HIGH),
        (1, 1, _LOW, _HIGH),
    )
    yield "last_key", ((_LOW, _HIGH), (_HIGH, _LOW), (_HIGH - 1, _HIGH)), (
        (0, 3, _LOW, _HIGH),
        (1, 3, _LOW, _HIGH),
        (0, 2, _LOW, _LOW + 1),
        (2, 3, _HIGH - 1, _HIGH),
        (0, 3, _LOW + 1, _HIGH - 1),
        (0, 3, _HIGH, _LOW),
    )
    yield "split_tie", ((-4, _LOW), (-4, _LOW), (7, _HIGH), (7, _HIGH), (-4, 0)), (
        (0, 5, -4, 7),
        (0, 2, -4, 7),
        (1, 4, -4, 7),
        (2, 5, 7, 8),
        (0, 5, -3, 7),
        (1, 4, 7, 7),
        (0, 5, -4, 7),
    )
    yield _batch("one_past", 17, 4, 4, False)
    yield _batch("short_runs", 33, 8, 7, True)
    yield _batch("odd_suffix", 65, 16, 10, False)
    yield _batch("almost_full", 127, 64, 13, True)
    yield _batch("unique_gap", 257, 256, 16, False)
    yield _batch("three_past", 515, 128, 23, True)
    yield _batch("long_runs", 3969, 8, 45, True)
    yield _batch("wide_gaps", 4093, 2048, 46, False)
