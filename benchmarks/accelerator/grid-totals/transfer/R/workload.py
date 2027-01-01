"""Score candidate time stretches in a two-track audio editor.

Each take has a fixed central beat. A stretch adds x frames at each end
of the first take and y at each end of the second. The editor proposes
one stretch for each track and checks six pairs of cue marks against
the gaps in that proposal. A mark halfway from the beat to an end moves
by half the extra frames on that side. Marks on opposite sides of their
beats move apart, while marks on the same side move in the same direction.

For an audition the editor charges a penalty per rendered sample frame
for squared displacement on each track and for squared mismatch between
the two stretches. The total over accepted auditions measures the cost
of previewing the whole set. All edits and weights are synthetic.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    xmax, ymax = max(0, width-1), max(0, height-1)
    target_x = (xmax*rng.randint(46, 54)+50)//100
    target_y = (ymax*rng.randint(46, 54)+50)//100
    slack_x = xmax*rng.randint(30, 34)//100
    slack_y = ymax*rng.randint(30, 34)//100

    # On an (N+1)-square with N >= 127 both slacks lie in [.292N, .34N].
    # The central box of half-width .20N fits inside the tolerance ellipse.
    # The near and far pairs limit both offsets to less than .356N since
    # their shorter arm is at most .30 times the longer one.
    #
    # Scaling coordinates by their slacks makes the boundaries tangent
    # to the unit circle before integer rounding. The six directions and
    # their opposites are spaced about 30 degrees apart.
    # Positions are fractions of a take's half-length in units of 2**-24.
    # An odd numerator paired with the halfway mark keeps subframe detail.
    half = 1 << 23
    rules = []
    for sign in (-1, 1):
        near = rng.randrange(half//4, 3*half//10) | 1
        mid = rng.randrange(11*half//10, 15*half//10)
        partner = rng.randrange(19*mid//20, 21*mid//20)
        far = rng.randrange(5*half//4, 7*half//4)
        short = rng.randrange(far//4, 3*far//10)
        for a, v in ((near, half), (partner, mid), (far, short)):
            # Combine the two independent timing allowances in quadrature.
            # Each pair bounds the signed change in its gap on both sides.
            u = sign*a
            gap = u*target_x + v*target_y
            tolerance = isqrt((u*slack_x)**2 + (v*slack_y)**2)
            rules.append((u, v, gap+tolerance))
            rules.append((-u, -v, tolerance-gap))

    # Original frame count across both takes in 20 ms blocks at 48 kHz.
    frames = 960*rng.randint(32, 80)
    sync = rng.randint(4, 6)
    p, q, r = sync+rng.randint(1, 3), -2*sync, sync+rng.randint(1, 3)
    # (frames + 2*x + 2*y) times (p*x*x + q*x*y + r*y*y)
    costs = (0, 0, 0, frames*p, frames*q, frames*r,
             2*p, 2*(p+q), 2*(q+r), 2*r)
    return width, height, tuple(rules), costs


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    p, r = c[6]//2, c[9]//2
    frames = c[3]//p
    q = c[4]//frames
    bands = []
    for i in range(0, len(rules), 2):
        u, v, upper = rules[i]
        bands.append((u, v, upper, rules[i+1][2]))

    total = 0
    for x in range(width):
        # Each cue pair gives an inclusive interval of second-track edits.
        first, last = 0, height-1
        for u, v, upper, neg_lower in bands:
            shift = u*x
            first = max(first, -((neg_lower+shift)//v))
            last = min(last, (upper-shift)//v)
            if first > last:
                break
        if first > last:
            continue
        length = frames+2*x
        fixed, mixed = p*x*x, q*x
        for y in range(height)[first:last+1]:
            total += (length+2*y)*(fixed + y*(mixed+r*y))
    return total
