"""Sum the pillar volume by telescoping the cubes of successive boundaries.

For a layer of thickness h and signed distance d from the waist,
(2*d+h)**3 - (2*d-h)**3 = 24*h*d**2 + 2*h**3.
The next distance is d-h, so all interior cubes cancel. The two surviving
bases are twice the mean distance plus and minus the total stack depth.
Expanding just their difference gives the expression below.
"""


def total(top, bottom, stride, waist_height, waist_side):
    # The generated stop is exactly one step past the last upper face.
    # Depth is n*h, at most 9*10**13, and zero for an empty stack.
    h = -stride
    depth = top - bottom
    twice_mean = (top - waist_height) + (bottom + h - waist_height)

    # Keep the full numerator in Python integers until the exact division.
    scaled_area = 12 * waist_side**2 + 3 * twice_mean**2 + depth**2 - h**2
    return depth * scaled_area // 12
