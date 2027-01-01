"""Tray volumes and credits sensitive to the order and kind of each update."""


def volume(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width * height
        length += step
        width -= 2
        height += 1
    return total


def credit(n, length, width, height, fill, price):
    total = 7
    trim = price + 1
    for t in range(n):
        area = length * width
        unused = height - fill
        total -= area * unused + trim * t
        length -= 1
        width += 2
        height += 3
        fill += 1
    return total * price + 11


def raised_first(n, length, width, height, step):
    total = 0
    for t in range(n):
        height += 1
        total += length * width * height
        length += step
        width -= 2
    return total


def trim_by_new_length(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width * height
        length += step
        width -= length
        height += 1
    return total


def trim_by_old_length(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width * height
        width -= length
        length += step
        height += 1
    return total


def alternating(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width * height
        length += step
        width *= -1
        height += 1
    return total


def full_layers(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width // height
        length += step
        width -= 2
        height -= 1
    return total


def cases():
    tray = (513, 8, 1200, 2, 3)
    linked = (401, 2, 100000, 5, 1)
    return (
        (volume, tray, {}),
        (volume, (389, 800, 806, 7), {"step": -2}),
        (volume, (0, None, "unused", None, None), {}),
        (volume, (1, 8, 12, 2, None), {}),
        (volume, (385.0, 4, 900, 2, 1), {}),
        (volume, (387, 1.25, 800, 3, 0.1), {}),
        (volume, (True, 3, 10, 2, False), {}),
        (credit, (512, 700, 60, 11, 8, 3), {}),
        (credit, (397, 400, 9, 6, 6), {"price": -1}),
        (credit, (-1, 2, 3, 4, 5, 2), {}),
        (raised_first, tray, {}),
        (raised_first, (1, 2, 3, 0, 1), {}),
        (trim_by_new_length, linked, {}),
        (trim_by_old_length, linked, {}),
        (alternating, tray, {}),
        (alternating, (514, 8, 1200, 2, 3), {}),
        (full_layers, (400, 25, 950, 400, 1), {}),
        (full_layers, (401, 25, 950, 400, 1), {}),
    )
