"""Module docstrings and quoted mathematical notation around integer sums."""


def cases():
    heading = (
        b'"""Moments of a row of sample points.\n\n'
        b'The distance from the first point is measured in millimeters.\n'
        b'"""\n\n'
        + b'# Each row uses the interval "0 <= x < n", also written [0, n).\n' * 90
    )
    cubes = heading + (
        b'def cubes(n):\n'
        b'    """Sum the cubes of the distances."""\n'
        b'    result = 0\n'
        b"    # For f(x) = x^3 the third derivative is f'''(x) = 6.\n"
        b'    for x in range(n):\n'
        b'        result += x ** 3  # "x^3" in the notes\n'
        b'    return result\n\n'
        b'unit = "mm^3"\n'
    )
    cube_line = heading.count(b"\n") + 1

    steps = b"""'''Staircase totals in centimeters.'''

def rise(n, height):
    # Step 'k' ends the interval (k - 1, k].
    total = 0
    for k in range(n):
        total += (k + 1) * height
    return total

def landing(height):
    return 2 * height

""" + b'# The drawing marks "h" as the height of a single step.\n' * 100

    odds = b'''"""The sum of the first n odd integers.

The closed form gives a useful check.

def odd_sum(n):
    return n * n
"""

def odd_sum(n):
    answer = 0
    for i in range(n):
        # Consecutive squares differ by "2i + 1".
        answer += 2 * i + 1
    return answer
'''

    bins = b'''"""Count pairs of distinct marks in a strip."""

def pairs_per_end(i):
    return i

def pairs(n):
    result = 0
# For right endpoint "i", choose the left endpoint in [0, i).
    for i in range(n):
        result += i
    return result

legend = "unordered pairs"
'''

    widths = (
        b'"""Widths of adjacent rectangles on a grid."""\r\n'
        b'# "w(i)" denotes the width of cell i.\r\n'
        b'def width(n):\r\n'
        b'    size = 0\r\n'
        b'    for i in range(n):\r\n'
        b"        size += i + 1  # w(0) = 1, w'(x) = 1\r\n"
        b'    return size'
    )
    return (
        (cubes, cube_line, "cubes"),
        (cubes, cube_line - 1, "cubes"),
        (steps, 3, "rise"),
        (steps, 3, "landing"),
        (odds, 5, "odd_sum"),
        (odds, 9, "odd_sum"),
        (bins, 3, "pairs"),
        (bins, 6, "pairs"),
        (widths, 3, "width"),
        (widths, 2, "width"),
    )
