"""Calculate the material volume of a layered test pillar in cubic nanometres.

The stage reads absolute heights in nanometres, working down from the top.
The pillar has a square waist. Its design area increases on either side by
the square of the distance from the waist. Each layer holds the area at
its upper face throughout its thickness. An empty stack uses no material.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    waist_height = rng.randint(100_000_000, 900_000_000)
    waist_side = rng.randint(200, 1500)
    top = waist_height + rng.randint(0, 5000)
    stride = -rng.randint(2, 9)
    bottom = top + n * stride
    return top, bottom, stride, waist_height, waist_side


def total(top, bottom, stride, waist_height, waist_side):
    volume = 0
    for height in range(top, bottom, stride):
        distance = height - waist_height
        area = waist_side ** 2 + distance ** 2
        volume += area * (-stride)
    return volume


def check(top, bottom, stride, waist_height, waist_side):
    """Sum the expansion of (offset - k * thickness) squared over layer indices."""
    thickness = -stride
    layers = max(0, (top - bottom + thickness - 1) // thickness)
    offset = top - waist_height
    indices = layers * (layers - 1) // 2
    squares = layers * (layers - 1) * (2 * layers - 1) // 6
    area_sum = (
        layers * (waist_side ** 2 + offset ** 2)
        - 2 * thickness * offset * indices
        + thickness ** 2 * squares
    )
    return thickness * area_sum
