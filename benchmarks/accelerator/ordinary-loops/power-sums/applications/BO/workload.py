"""Stress a line scanner's integer moment calculation with uniform illumination.

Each pixel of a synthetic row contributes one sample. The optical axis can
sit up to 15 pixels either side of the nominal centre, even outside a short
row. The sum of twelfth powers of distances from that axis, in pixels to the
twelfth power, gives the unnormalised moment. An empty row contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    reference = n // 2 + rng.randint(-15, 15)
    return n, reference


def total(n, reference):
    moment = 0
    for pixel in range(n):
        deviation = pixel - reference
        fourth = (deviation ** 2) ** 2
        moment += fourth ** 3
    return moment


def check(n, reference):
    """Count the pixels at each positive distance. A central pixel adds zero."""
    nearest = max(1, -reference, reference - (n - 1))
    farthest = max(reference, n - 1 - reference)
    moment = 0
    for distance in range(nearest, farthest + 1):
        left = 0 <= reference - distance < n
        right = 0 <= reference + distance < n
        moment += (left + right) * distance ** 12
    return moment
