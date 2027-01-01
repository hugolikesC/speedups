"""Sum the plastic volume of a run of spacers using integer power sums.

The solid face area at index i is quadratic. Multiplying by the linearly
increasing thickness requires only the sums of 1, i, i squared and i cubed
over indices zero through n - 1. All four sums vanish for an empty run.
"""


def total(n, length, width, thickness, hole,
          length_step, width_step, thickness_step, hole_step):
    # Expand the outer rectangle minus the square opening.
    area = length * width - hole * hole
    linear = length * width_step + width * length_step - 2 * hole * hole_step
    quadratic = length_step * width_step - hole_step * hole_step

    indices = n * (n - 1) // 2
    squares = indices * (2 * n - 1) // 3
    cubes = indices * indices

    # Sum the area and the area weighted by the thickness increment index.
    faces = area * n + linear * indices + quadratic * squares
    weighted = area * indices + linear * squares + quadratic * cubes
    return thickness * faces + thickness_step * weighted
