"""Count millimetres of cable for a sequence of rectangular rooms.

Each room needs one complete run along its four walls. Width and length
start at the first room's dimensions and grow by fixed amounts between
rooms. All measurements are in millimetres. The result excludes spare
cable and connections between rooms. Large counts extend the same pattern
for synthetic tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randrange(3000, 6001, 50)
    length = rng.randrange(4500, 9501, 50)
    width_step = rng.randint(1, 25)
    length_step = rng.randint(1, 25)
    return n, width, length, width_step, length_step


def total(n, width, length, width_step, length_step):
    cable = 0
    for _ in range(n):
        cable += 2 * (width + length)
        width += width_step
        length += length_step
    return cable


def check(n, width, length, width_step, length_step):
    if n == 0:
        return 0
    last_width = width + (n - 1) * width_step
    last_length = length + (n - 1) * length_step
    # The mean perimeter is half the sum of the first and last perimeters.
    return n * (width + last_width + length + last_length)
