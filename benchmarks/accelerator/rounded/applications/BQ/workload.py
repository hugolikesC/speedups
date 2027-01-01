"""Paint cost in microdollars for a set of rectangular sign samples.

A plotter paints one sample per height, increasing by one millimetre each
time. Each raster cell covers one square millimetre. A partial final column
uses a full column of paint so the rectangle covers the requested width.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    a, d = rng.choice(((2, 3), (9, 16), (5, 4), (4, 3), (3, 2), (16, 9)))
    first = rng.randint(80, 500)
    setup = rng.randint(50, 400) * 1000
    pass_fee = rng.randint(10, 90)
    paint = rng.randint(3, 18)

    # Adding d - 1 rounds the ideal width a * height / d up to whole cells.
    b = a * first + d - 1
    # Each horizontal pass incurs a start fee and paints y cells.
    c = (setup + first * pass_fee, pass_fee, first * paint, 0, paint,
         0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    first = (b - d + 1) // a
    pass_fee, paint = c[1], c[4]
    setup = c[0] - first * pass_fee
    total = 0
    for x in range(n):
        height = first + x
        width = -((-a * height) // d)
        total += setup + height * (pass_fee + width * paint)
    return total
