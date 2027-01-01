"""Signed volumes with moving edges, fixed offsets and endpoint crossings.

A correct sum uses the dimensions at the charge, preserves initial offsets
and performs every update, even one that raises after the final charge.
"""


def volume(n, width, height, depth, widen, trim, rise, scale):
    amount = 17
    for t in range(n):
        amount += width * height * depth
        width += widen
        height -= trim
        depth += rise
    return amount * scale - 5


def moving_edges(n, left, right, bottom, top, offset):
    balance = 9
    origin = offset - 1
    for t in range(n):
        width = right - left
        height = top - bottom
        balance -= width * height * (t + origin)
        left += 1
        right -= 1
        bottom -= 2
        top += 1
    return balance


def fixed_reference(n, width, height, depth, shift):
    amount = 0
    reference = width + shift
    for t in range(n):
        amount += (width - reference) ** 2 * (height - depth)
        width -= 3
        height += 2
        depth -= 1
    return amount


def trim_first(n, width, height, depth):
    amount = 0
    for t in range(n):
        width -= 1
        amount += width * height * depth
        height += 2
        depth += 1
    return amount


def final_width(n, width, height, depth):
    amount = 1
    for t in range(n):
        amount += width * height * depth
        width -= 1
        height += 2
        depth += 1
    return amount * width + 4


def shared_step(n, width, height, depth):
    amount = 0
    for t in range(n):
        amount += width * height * depth
        width += 1
        height -= width
        depth -= 2
    return amount


def squared_face(n, width, height, depth):
    amount = 0
    for t in range(n):
        face = width * height - depth ** 2
        amount += face ** 2
        width += 2
        height += 1
        depth -= 1
    return amount


def cases():
    return (
        (volume, (0, 4, 3, 2, None, 1, -1, -2), {}),
        (volume, (1, 4, 3, 2, -4, 3, -2, -2), {}),
        (volume, (1, 4, 3, 2, 1, 2, None, 1), {}),
        (volume, (900, 4, 3, 2, 1, 2, None, 0), {}),
        (volume, (-2, 1, 2, 3, 0, 0, 0, 3), {}),
        (volume, (384, -384, 7, 1, 1, -2, -1, 2), {}),
        (volume, (385, -384, 7, 1, 1, -2, -1, 2), {}),
        (volume, (386, -384, 7, 1, 1, -2, -1, 2), {}),
        (volume, (641, 2**42, -2**25, 37, -5, 0, 7), {"scale": -3}),
        (volume, (483, 1.25, 3, 4, 1, 2, 3, 1), {}),
        (volume, (513.0, 3, 4, 7, 1, -2, 8, 1), {}),
        (moving_edges, (701, -700, 700, 0, 4, -349), {}),
        (moving_edges, (702, 700, -700, 3, -6), {"offset": 1}),
        (moving_edges, (513, 0, 0, 5, 5, 0), {}),
        (fixed_reference, (769, 10, -45, 12, -12), {}),
        (fixed_reference, (768, -27, 20, 1, 0), {}),
        (trim_first, (516, 516, 4, -5), {}),
        (final_width, (516, 516, 4, -5), {}),
        (final_width, (517, 516, 4, -5), {}),
        (shared_step, (490, -2, 50, 7), {}),
        (squared_face, (580, 0, -3, 1), {}),
        (squared_face, (4, 2, 3, -4), {}),
    )
