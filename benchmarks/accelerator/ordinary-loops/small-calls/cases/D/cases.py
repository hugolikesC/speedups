"""Test range width when the endpoints straddle zero or move together.

Two small magnitudes can span 385 positions. The same five-position
window can also sit far from zero. Literal endpoints and a default start
test whether the full interval can be inferred from one argument.
"""


def window(start, stop):
    return sum(i * i + 2 * i + 5 for i in range(start, stop))


def fixed_start(stop):
    return sum(i * i + 2 * i + 5 for i in range(-192, stop))


def fixed_stop(start):
    return sum(i * i + 2 * i + 5 for i in range(start, 193))


def stop_first(stop, /, *, start=-192):
    total = 0
    for i in range(start, stop):
        total += i * i + 2 * i + 5
    return total


def cases():
    return [
        (window, (-2, 3), {}),
        (window, (3, -2), {}),
        (window, (-10**12 - 2, -10**12 + 3), {}),
        (window, (10**12 - 2, 10**12 + 3), {}),
        (window, (10**12, -10**12), {}),
        # Change the right endpoint, then the left, around the same span.
        (window, (-192, 191), {}),
        (window, (-192, 192), {}),
        (window, (), {"stop": 193, "start": -192}),
        (window, (-191, 193), {}),
        (window, (-190, 193), {}),
        (fixed_start, (191,), {}),
        (fixed_start, (192,), {}),
        (fixed_start, (193,), {}),
        (fixed_stop, (-190,), {}),
        (fixed_stop, (-191,), {}),
        (fixed_stop, (-192,), {}),
        (stop_first, (193,), {}),
        (stop_first, (193,), {"start": -191}),
        (stop_first, (True,), {"start": -2}),
        (window, (3.0, -2), {}),
    ]
