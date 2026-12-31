"""Range queries on descending plateaus with one changed reading."""

_LOW = -(1 << 31)
_HIGH = (1 << 31) - 1


def _windows(n, p):
    if n <= 20:
        for left in range(n + 1):
            for right in range(left, n + 1):
                yield left, right
        return

    yield from (
        (0, 0), (0, n), (n, n), (0, 1), (n - 1, n),
        (p, p), (p, p + 1), (p + 1, p + 1),
        (p - 1, p), (p + 1, p + 2), (p - 1, p + 2), (0, n),
    )
    # Hold one end fixed while the other moves just across the exception.
    steps = min(38, p, n - p - 1)
    span = max(1, steps - 1)
    for i in range(steps):
        left = i * (p - 1) // span
        right = n - i * (n - p - 2) // span
        yield from (
            (left, p), (left, p + 1), (left, p + 2),
            (p + 1, right), (p, right), (p - 1, right),
        )


def _pair(name, base, p, replacement):
    n = len(base)
    values = base[:p] + (replacement,) + base[p + 1:]
    requests = tuple(_windows(n, p))
    yield name + "_dip", values, requests
    # Reflection plus bitwise complement preserves the descending background.
    reflected = tuple(~x for x in reversed(values))
    windows = tuple((n - right, n - left) for left, right in requests)
    yield name + "_peak", reflected, windows


def cases():
    yield from _pair("tiny", (_HIGH,) * 3, 1, _LOW)
    yield from _pair("step", (_HIGH,) * 4 + (_LOW,) * 2, 2, _LOW)
    yield from _pair("zero", (_HIGH,) * 3 + (0,) * 5 + (_LOW,) * 3, 4, -1)
    balanced = (_HIGH,) * 17 + (1,) * 18 + (_LOW,) * 17
    yield from _pair("balanced", balanced, 25, 0)
    stairs = tuple(_HIGH - i // 37 for i in range(3072)) + (_LOW,)
    yield from _pair("stairs", stairs, 1536, _LOW)
    yield from _pair("fringe", (_HIGH,) * 4095 + (_LOW,), 4055, _LOW + 1)
