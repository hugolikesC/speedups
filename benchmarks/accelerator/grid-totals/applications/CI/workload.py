"""Measure the spread of paint samples within a triangular stencil.

Two rays from the upper left corner point at marks on the right and
bottom edges of the canvas. The line joining the upper right and lower
left corners closes the wedge. Sample each pixel once if its centre
lies inside or on the outline, with x increasing right and y down.

A straight brush guide passes through the upper left corner in one of
two preset directions, (4,3) or (3,4). The score sums squared distances
perpendicular to the guide, in hundredths of a square pixel. A larger
score at equal sample count indicates a wider spread about the guide.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Keep nonzero edge directions even on an empty canvas.
    w, h = max(width, 1), max(height, 1)
    rise = max(1, (rng.randint(2, 8)*h + 8)//16)
    run = max(1, (rng.randint(2, 8)*w + 8)//16)

    # For centres X=x+1/2, Y=y+1/2 the edges require rise*X <= w*Y,
    # run*Y <= h*X and h*X+w*Y <= w*h. Move the half-pixel terms
    # to the right and round down because the left side is integral.
    rules = ((rise, -w, (w-rise)//2),
             (-h, run, (h-run)//2),
             (h, w, w*h - (w+h+1)//2))

    # The guide vector has length five. Twice the cross product of the
    # centre with the guide gives signed distance in tenths of a pixel.
    dx, dy = rng.choice(((4, 3), (3, 4)))
    a, b, t = 2*dy, -2*dx, dy-dx
    c = (t*t, 2*a*t, 2*b*t, a*a, 2*a*b, b*b, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Check each column against the three edges and square the distance."""
    if not width or not height:
        return 0
    (rise, neg_w, top), (neg_h, run, bottom), (cx, cy, cap) = rules
    w = -neg_w
    a, b = isqrt(c[3]), isqrt(c[5])
    t = c[1]//(2*a)
    total = 0
    for x in range(width):
        low = (rise*x - top + w - 1)//w
        high = min((bottom-neg_h*x)//run, (cap-cx*x)//cy)
        if low > high:
            continue
        offset = a*x+t
        for y in range(height):
            if y > high:
                break
            if y >= low:
                distance = offset - b*y
                total += distance * distance
    return total
