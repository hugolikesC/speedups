"""Score alignment previews for a movable on-screen keyboard.

A layout editor can shift the keyboard x pixels right and y pixels down
from its parked position. Six pairs of parallel guides form a beveled
target around the desired translation. A layout fits when its projected
error in every guide direction is at most the tolerance in pixels.

The preview moves one pixel per frame along one axis and then the other.
At each frame the editor adds the squared displacement from the parked
position for the two end keys in each of three rows. The score sums these
six-key motion costs across all accepted layouts, in pixel² frames.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    travel_x = max(0, width-1)
    travel_y = max(0, height-1)
    cx = (rng.randint(44, 56)*travel_x + 50)//100
    cy = (rng.randint(44, 56)*travel_y + 50)//100
    # Tie the tolerance to the shorter travel so the guides keep the
    # same angles on a wide or tall display. The allowed offsets include
    # the disk of this radius and stay inside its bounding square.
    radius = rng.randint(30, 39)*min(travel_x, travel_y)//100

    # The skin's bevel angle is near 30 degrees. The odd component
    # and the power of two have no common factor. Both exceed a million.
    d = 1 << 22
    a = rng.randrange(2_300_001, 2_500_000, 2)
    # A projection onto (u,v) divides the dot product by its length.
    # The dot product is integral, so the square root can round down.
    reach = isqrt(radius*radius*(d*d+a*a))
    rules = [(1, 0, cx+radius), (-1, 0, radius-cx),
             (0, 1, cy+radius), (0, -1, radius-cy)]
    for u, v in ((d, a), (-d, a), (a, d), (-a, d)):
        center = u*cx + v*cy
        rules.extend(((u, v, reach+center), (-u, -v, reach-center)))

    # The moving coordinate contributes 6*(1²+...+k²) = k+3k²+2k³.
    # The first coordinate stays at its final value during every frame
    # of the second move, contributing 6*x²*y or 6*x*y².
    x_first = rng.choice((True, False))
    mixed = (6, 0) if x_first else (0, 6)
    cost = (0, 1, 1, 3, 0, 3, 2, *mixed, 2)
    return width, height, tuple(rules), cost


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    ((_, _, right), (_, _, neg_left), (_, _, bottom), (_, _, neg_top),
     (d, a, u0), (_, _, l0), (_, _, u1), (_, _, l1),
     (_, _, u2), (_, _, l2), (_, _, u3), (_, _, l3)) = rules
    total = 0
    for x in range(width):
        if x < -neg_left:
            continue
        if x > right:
            break
        # Test the four oblique guide pairs once per horizontal shift.
        dx, ax = d*x, a*x
        low = -min(neg_top, (l0+dx)//a, (l1-dx)//a, (l2+ax)//d, (l3-ax)//d)
        high = min(bottom, (u0-dx)//a, (u1+dx)//a, (u2-ax)//d, (u3+ax)//d)
        if low > high:
            continue
        horizontal = x*(x+1)*(2*x+1)
        linear = 1+c[7]*x*x
        quadratic = 3+c[8]*x
        for y in range(height):
            if y < low:
                continue
            if y > high:
                break
            total += horizontal + y*(linear + y*(quadratic + 2*y))
    return total
