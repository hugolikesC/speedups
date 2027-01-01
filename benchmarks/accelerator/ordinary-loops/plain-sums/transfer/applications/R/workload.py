"""Count periods when two conveyor displays show the same station.

Both belts start at station zero. Each display is read at the start of
each period, then advances by a fixed whole number of stations. Station
numbers wrap from stations - 1 back to zero. An empty run has no readings.
"""

from math import gcd
from random import Random


def generate(seed, n):
    rng = Random(seed)
    stations = rng.randint(4, 36)
    left_rate, right_rate = rng.sample(range(1, min(stations, 9)), 2)
    return n, stations, left_rate, right_rate


def total(periods, stations, left_rate, right_rate):
    # At time t the relative travel is t times the rate difference.
    # This is a whole number of laps exactly at multiples of the interval.
    interval = stations // gcd(stations, left_rate - right_rate)
    return (periods + interval - 1) // interval


def check(periods, stations, left_rate, right_rate):
    left = right = matches = 0
    for _ in range(periods):
        if left == right:
            matches += 1
        left = (left + left_rate) % stations
        right = (right + right_rate) % stations
    return matches
