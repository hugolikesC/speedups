"""Check signed calibration errors at the edges of a large coordinate range.

The windows are short even when an endpoint lies one unit past the limit.
Negating a square differs from squaring a negative. The expanded cube also
tests cancellation between terms much larger than the final reading.
"""


def expanded_cube(start, stop, step):
    # Each term equals (position - 10**15)**3.
    charge = 0
    for position in range(start, stop, step):
        square = (-(-1_000_000_000_000_000)) ** 2
        cube = (-(-(-1_000_000_000_000_000))) ** 3
        charge += (position ** 3 - 3 * 1_000_000_000_000_000 * position ** 2
                   + 3 * square * position + cube)
    return charge


def square_delta(start, stop, reference):
    return sum((-(-x)) ** 2 - (-reference) ** 2 for x in range(start, stop))


def twelfth_delta(start, stop, reference):
    charge = 0
    for x in range(start, stop):
        nominal = (-(-(+reference))) ** 3
        actual = (-(-x)) ** 2
        charge += (actual ** 3) ** 2 - (nominal ** 2) ** 2
    return charge


def area_error(left, right, bottom, top, reference):
    # The signed product cancels the squared reference at (r, -r) for r
    # equal to the reference.
    charge = 0
    for x in range(left, right):
        for y in range(bottom, top):
            offset = -(-reference) ** 2
            error = x * y - offset
            charge -= -(error ** 3) ** 2
    return charge


def outside_window(scale):
    # Both the lower bound and the calibration literal cross the limit.
    return sum(scale * (x ** 2 - (-(-1_000_000_000_000_001)) ** 2)
               for x in range(-1_000_000_000_000_001, -999_999_999_999_616))


def thirteenth(start, stop, reference):
    # The extra linear factor puts this polynomial just beyond degree 12.
    charge = 0
    for x in range(start, stop):
        delta = x - (-(-reference))
        sixth = (delta ** 2) ** 3
        charge += delta * sixth ** 2
    return charge


def cases():
    edge = 10**15
    return [
        (expanded_cube, (edge - 385, edge, 1), {}),
        (expanded_cube, (edge - 383, edge + 1, 1), {}),
        (expanded_cube, (edge + 1, edge - 384), {"step": -1}),
        (expanded_cube, (edge, edge - 770, -2), {}),
        (expanded_cube, (edge + 1, edge - 2, -1), {}),
        (expanded_cube, (edge + 1, edge, 1), {}),
        (expanded_cube, (edge - 1, edge + 1, 0), {}),
        (square_delta, (-edge, -edge + 384, edge), {}),
        (square_delta, (-edge - 1, -edge + 384, -edge), {}),
        (square_delta, (edge, edge + 1), {"reference": -edge - 1}),
        (twelfth_delta, (edge - 400, edge, -edge), {}),
        (twelfth_delta, (-edge - 1, -edge + 400, edge + 1), {}),
        (twelfth_delta, (-2, 3, edge), {}),
        (area_error, (edge - 20, edge, -edge, -edge + 20, -edge), {}),
        (area_error, (edge - 19, edge + 1, -edge - 1, -edge + 19, edge), {}),
        (area_error, (edge, edge + 1, -edge, -edge + 1, edge), {}),
        (outside_window, (-3,), {}),
        (thirteenth, (edge - 386, edge, edge), {}),
        (thirteenth, (-193, 194, 0), {}),
        (thirteenth, (-edge - 1, -edge + 384, edge), {}),
    ]
