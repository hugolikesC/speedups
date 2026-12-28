"""Pack signed horizontal coordinates for a reservation timeline."""

from random import Random
from struct import Struct


def label():
    return (
        "Lay out a week of meeting room bookings on a shared time axis",
        "Redraw one demo area with appointments on a half-hour grid",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Slots are five minutes from 08:00. Each pair is a half-open booking.
    week = bytearray()
    for _day in range(5):
        for _room in range(36):
            start = pick(13)
            while start + 3 <= 144:
                end = min(144, start + 3 * (1 + pick(6)))
                week.extend((start, end))
                start = end + pick(10)

    # One panel of twelve booths, 09:00 to 17:00, with some unbooked slots.
    panel = bytearray()
    for _booth in range(12):
        for start in range(12, 108, 6):
            if pick(4):
                panel.extend((start, start + 6))

    return {
        "ordinary": ("sensor", (6 * (1 + pick(10)), 2 + pick(6)), bytes(week)),
        "adverse": ("sensor", (6 * (2 + pick(8)), 5 + pick(8)), bytes(panel)),
    }


def special(payload):
    """Use the arithmetic progression of pixel positions along the axis."""
    _, (origin, scale), points = payload
    axis = range(-origin * scale, (256 - origin) * scale, scale)
    n = len(points)
    if n < len(axis):
        return Struct(f"<{n}h").pack(*map(axis.__getitem__, points))

    # One signed packing operation supplies both byte tables for this view.
    packed = Struct("<256h").pack(*axis)
    coordinates = bytearray(2 * n)
    coordinates[::2] = points.translate(packed[::2])
    coordinates[1::2] = points.translate(packed[1::2])
    return bytes(coordinates)
