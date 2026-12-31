"""Daily legs of a seven-hub parcel delivery circuit."""

from itertools import cycle, islice
from random import Random


def _leg(km, one, two, three):
    return (
        (0, 1, 0, 0, 0, two),
        (0, 0, 0, 0, 0, three),
        (0, 0, 1, 0, 0, km),
        (km, km, 0, 1, 0, km * (one + two + three)),
        (1, 0, 0, 0, 1, one),
    )


def generate(seed, ticks):
    bits = Random(seed).getrandbits
    week = tuple(_leg(90 + bits(7), 14 + bits(5), 5 + bits(4), 2 + bits(3))
                 for _ in range(7))
    # The van is already in service when the new reporting week starts.
    due = week[-1][0][-1] + week[-2][1][-1]
    later = week[-1][1][-1]
    return (due, later, 0, 0, 0), week, ticks


def direct(state, schedule, ticks):
    due, later, distance, parcel_km, delivered = state
    legs = tuple((day[2][-1], day[3][-1], day[4][-1], day[0][-1], day[1][-1])
                 for day in schedule)
    for km, new_parcel_km, one, two, three in islice(cycle(legs), ticks):
        distance += km
        parcel_km += (due + later) * km + new_parcel_km
        delivered += due + one
        due, later = later + two, three
    return due, later, distance, parcel_km, delivered
