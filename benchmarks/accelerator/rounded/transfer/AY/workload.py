"""Receiving and inspection time in milliseconds across delivery sizes.

An aisle of spare parts grows from the receiving desk. For each possible
delivery of x packets, staff scan the packets and unpack them into bins.
Even a partially filled shelving section needs its own inspection tray.
One worker takes a tray to each section midpoint and returns to the desk.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pieces = rng.randint(7, 19)
    shelves = rng.randint(5, 7)
    bins_per_shelf = rng.randint(10, 15)
    capacity = shelves * bins_per_shelf * rng.randint(240, 480)
    on_hand = rng.randint(1, 3 * capacity)

    setup_ms = rng.randint(30, 90) * 1000
    scan_ms = rng.randint(250, 720)
    tray_ms = rng.randint(12, 38) * 1000
    width_mm = rng.randint(1100, 1450)

    # Loose parts can share bins. Round up once after counting all pieces.
    offset = on_hand + capacity - 1
    # Round trips span 1, 3, ..., 2*y-1 section widths, totaling y*y.
    # At one metre per second each millimetre takes one millisecond.
    c = (setup_ms, scan_ms, tray_ms, 0, 0, width_mm, 0, 0, 0, 0)
    return n, pieces, offset, capacity, c


def direct(n, a, b, d, c):
    on_hand = b - d + 1
    setup, scan, tray, width = c[0], c[1], c[2], c[5]
    total = 0
    for packets in range(n):
        full, leftover = divmod(on_hand + packets * a, d)
        sections = full + (leftover != 0)
        average_trip = sections * width
        total += setup + scan * packets + sections * (tray + average_trip)
    return total
