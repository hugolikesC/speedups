"""Sum squared position errors along a linear encoder scan, in ticks squared.

A fixed calibration mark lies a few ticks from machine zero. The scanner
samples every second or third tick. Moving the scan window along the rail
leaves the mark in place, so each error uses the absolute encoder reading.
An empty window contributes zero.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    stride = rng.randint(2, 3)
    reference = rng.randint(1, 5)
    if distant:
        start += 10**10
    stop = start + n * stride
    return start, stop, stride, reference


def total(start, stop, stride, reference):
    return sum((position - reference) ** 2 for position in range(start, stop, stride))


def check(start, stop, stride, reference):
    """Advance the squared error using its constant second difference."""
    offset = start - reference
    square = offset * offset
    difference = stride * (2 * offset + stride)
    second = 2 * stride * stride
    result = 0
    for _ in range((stop - start) // stride):
        result += square
        square += difference
        difference += second
    return result
