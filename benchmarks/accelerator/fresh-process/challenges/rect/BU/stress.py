"""Reverse batches containing empty selections and canceling weights."""

LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def _directions(label, rows, requests):
    yield label, rows, requests
    yield label + "-back", rows, requests[::-1]


def _nested(rows):
    # Drop either end of a symmetric window to break one pair.
    half = len(rows) // 2
    for i in range(half):
        left = (13 * i) % half
        right = len(rows) - left
        key = rows[left][0]
        yield left, right, key + 1, key + 2
        yield left, right, key, HIGH
        yield left + 1, right, key, HIGH
        yield left, right - 1, key, HIGH


def _split(rows):
    # The two halves have equal counts and opposite wide sums.
    half = len(rows) // 2
    for i in range(60):
        key = 2 * ((53 * i) % 127 - 63)
        yield 0, len(rows), key + 1, key + 2
        yield 0, len(rows), key, key + 1
        yield 0, half, key, key + 1
        yield half, len(rows), key, key + 1


def _shifted(rows):
    # Repeat the original query on both sides of a one-position change.
    pairs = len(rows) // 2
    for i in range(59):
        left = 2 * ((97 * i) % 601)
        right = 2 * (pairs - (71 * i) % 401)
        key = rows[left][0]
        stop = key + 1 + (173 * i) % pairs
        yield left, right, key + 1, key + 2
        yield left, right, key, stop
        yield left + 1, right, key, stop
        yield left, right, key, stop


def cases():
    yield from _directions(
        "pair", ((0, 7), (0, -7)),
        ((0, 2, 1, 2), (0, 2, 0, 1), (0, 1, 0, 1), (1, 2, 0, 1),
         (0, 0, LOW, HIGH), (2, 2, LOW, HIGH), (0, 2, 0, 1)),
    )
    yield from _directions(
        "signed-edges",
        ((LOW, LOW), (LOW, HIGH), (LOW, 1), (HIGH, 99),
         (HIGH - 1, HIGH), (HIGH - 1, HIGH), (HIGH - 1, LOW), (HIGH - 1, LOW)),
        ((0, 3, LOW, LOW), (0, 3, LOW, LOW + 1), (0, 1, LOW, HIGH),
         (3, 4, HIGH - 1, HIGH), (4, 6, HIGH - 1, HIGH),
         (6, 8, HIGH - 1, HIGH), (0, 8, HIGH, LOW), (0, 8, LOW, HIGH)),
    )
    yield from _directions(
        "interleaved",
        ((-2, 9), (-1, 4), (0, -13), (1, 0), (0, 13),
         (-1, -4), (-2, -9), (2, 6), (2, -6)),
        ((0, 7, 2, 3), (0, 7, -1, 0), (1, 6, -1, 1), (0, 7, -2, 1),
         (0, 9, 1, 2), (0, 9, -2, 3), (0, 8, 2, 3), (8, 9, 2, 3),
         (0, 9, 3, -3), (0, 7, -1, 0), (0, 3, -2, 0)),
    )
    flank = tuple((2 * i - 32, i + 1) for i in range(33))
    rows = flank + ((34, 0),) + tuple((key, -w) for key, w in reversed(flank))
    yield from _directions("nested", rows, tuple(_nested(rows)))

    first = tuple((2 * ((37 * i) % 127 - 63), HIGH - i) for i in range(2048))
    rows = first + tuple((key, -w) for key, w in first)
    yield from _directions("split-halves", rows, tuple(_split(rows)))

    rows = tuple(
        (2 * ((233 * i) % 1531) - 1530, sign * (i + 1) * 1_000_000)
        for i in range(1531)
        for sign in (1, -1)
    )
    yield from _directions("shifted", rows, tuple(_shifted(rows)))
