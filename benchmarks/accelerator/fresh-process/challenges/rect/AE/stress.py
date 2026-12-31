"""Range filters over narrow clusters separated by large empty key gaps."""

_LOW = -(1 << 31)
_HIGH = (1 << 31) - 1
_STRETCHED = (_LOW, _LOW + 1, -3, -2, -1, 0, 1, 2, 3, _HIGH - 1, _HIGH)


def _core(n):
    return tuple(((5 * i + i // 9) % 7 - 3, 37 * i % 211 - 105) for i in range(n))


def _empty(n, i):
    x = 37 * i % (n + 1)
    if i % 4 == 0:
        return x, x, _LOW, _HIGH
    if i % 4 == 1:
        return 0, x, 0, 0
    if i % 4 == 2:
        return x, n, _HIGH, _LOW
    return 0, n, 2, -1


def _twins():
    # Change the distances between keys without changing their relative order.
    n = 4096
    a, b = n // 3, 2 * n // 3
    rows = ((-5, _LOW),) + _core(a - 1) + ((-4, _HIGH),)
    rows += _core(b - a - 1) + ((4, -17),) + _core(n - b - 2) + ((5, 39),)
    spans = ((0, n), (0, 1), (n - 1, n), (0, n - 1), (1, n),
             (a, a + 1), (b, b + 1), (a, a))
    spans += tuple((193 * j % 2048, n - 293 * j % 2048) for j in range(1, 17))
    bands = ((-5, 5), (-5, -4), (-4, -3), (-3, 4), (4, 5),
             (-2, 1), (0, 1), (1, 5), (3, 3), (3, -3))
    requests = tuple((l, r, lo, hi) for l, r in spans for lo, hi in bands)
    yield "compact_control", rows, requests
    wide = tuple((_STRETCHED[key + 5], weight) for key, weight in rows)
    filters = tuple((l, r, _STRETCHED[lo + 5], _STRETCHED[hi + 5])
                    for l, r, lo, hi in requests)
    yield "stretched_edges", wide, filters


def cases():
    low, high = _LOW, _HIGH
    yield "no_rows", (), ((0, 0, low, high), (0, 0, 0, 0), (0, 0, high, low))
    yield "no_filters", _core(96) + ((high, 1),), ()

    yield "top_excluded", ((high, -7),), (
        (0, 1, low, high), (0, 1, high - 1, high), (0, 1, high, high), (1, 1, high, low))
    yield "bottom_included", ((low, low),), (
        (0, 1, low, low + 1), (0, 1, low, high), (0, 1, low + 1, high),
        (0, 1, low, low), (0, 1, high, low))

    rows = ((0, high), (0, high), (0, -high), (0, -high),
            (0, 0), (high - 1, low), (high, 37))
    yield "cancelled_group", rows, (
        (0, 2, 0, 1), (0, 5, 0, 1), (1, 3, 0, 1), (2, 4, 0, 1),
        (0, 7, low, high), (5, 7, high - 1, high), (0, 6, high, low),
        (0, 6, 0, 0), (6, 6, low, high), (0, 5, 0, 1))

    far = 1_000_000_000
    rows = _core(11) + ((-far, 9),) + _core(13) + ((far, -9),) + _core(11)
    yield "empty_key_gaps", rows, (
        (0, 37, -far + 1, -3), (0, 37, 4, far), (0, 37, -far, -far + 1),
        (0, 37, far, far + 1), (0, 37, far, -far), (11, 11, -far, far + 1))

    rows = ((low, -1),) + _core(255) + ((high, 1),)
    yield "all_empty", rows, tuple(_empty(257, i) for i in range(171))

    rows = _core(256) + ((high - 1, high),) + _core(256)
    yield "one_match", rows, tuple(
        (256, 257, high - 1, high) if i == 117 else _empty(513, i) for i in range(239))

    rows = _core(511) + ((low + 1, low), (high - 1, high)) + _core(512)
    ends = (0, 511, 512, 513, 1025)
    bands = ((low, high), (low, low + 1), (low + 1, low + 2), (high - 1, high),
             (-3, 4), (0, 0), (high, low), (2, -2), (-4, 0), (0, 4))
    yield "adjacent_outliers", rows, tuple(
        (l, r, lo, hi) for l in ends for r in ends if l <= r for lo, hi in bands)

    rows = ((7, high),) * 800 + ((low, low),) + ((7, high),) * 1999
    rows += ((high, high),) + ((7, high),) * 782
    bands = ((7, 8), (6, 7), (low, 8), (7, high), (8, high),
             (7, 7), (8, 7), (low, high))
    yield "heavy_plateau", rows, tuple(
        (47 * i % 1791, len(rows) - 31 * i % 1791, *bands[i % 8]) for i in range(232))

    yield from _twins()
