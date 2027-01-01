"""Score brightness pairs in a synthetic texture filtering test.

Two neighboring texels have integer linear brightness codes x and y.
The test compares their interpolated brightness at five positions and
their signed contrast against a reference pair. Each endpoint has an
independent error allowance in code units. A weighted reading combines
the two allowances in quadrature, with the same weights as the reading.

Sum squared contrast weighted by total brightness over all passing pairs.
A small fixed pedestal per texel gives dark edges a nonzero weight.
The score is in cubed code units.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    xmax = max(0, width-1)
    ymax = max(0, height-1)
    xref = xmax*rng.randint(45, 55)//100
    yref = ymax*rng.randint(45, 55)//100
    tolerance = rng.randint(26, 32)
    phase = rng.randint(-2, 2)
    pedestal = rng.randint(1, 8)

    # On a square with maximum code N, errors up to N/6 per endpoint
    # always pass since sqrt(2)/6 < 0.26. One outer tap puts at least
    # 7/8 of its weight on the larger absolute error. Even with opposite
    # signs, 3/4 of that error must fit in a margin of at most 0.32*N.

    # Sample at the centers of fixed-point bins along the ramp. A common
    # phase in percentage points moves the five taps together. The weight
    # on y is odd, so the two weights summing to a power of two are coprime.
    bins = 1 << 20
    rules = []
    for percent in (10, 30, 50, 70, 90):
        v = 2*(bins*(percent+phase)//100) + 1
        u = 2*bins-v
        target = u*xref + v*yref
        # Multiply through by the common denominator to work in integers.
        margin = isqrt((u*xmax*tolerance)**2 + (v*ymax*tolerance)**2)//100
        rules.append((u, v, target+margin))
        rules.append((-u, -v, margin-target))

    # The contrast reading is y-x. Its weights have opposite signs.
    target = yref-xref
    margin = isqrt((xmax*tolerance)**2 + (ymax*tolerance)**2)//100
    rules.extend(((-1, 1, target+margin), (1, -1, margin-target)))

    # (x-y)^2 * (x+y+2*pedestal)
    base = 2*pedestal
    c = (0, 0, 0, base, -2*base, base, 1, -1, -1, 1)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Intersect the five tap intervals and the contrast interval per x."""
    if not width or not height:
        return 0
    ((u0, v0, hi0), (_, _, neg0), (u1, v1, hi1), (_, _, neg1),
     (u2, v2, hi2), (_, _, neg2), (u3, v3, hi3), (_, _, neg3),
     (u4, v4, hi4), (_, _, neg4), (_, _, rise), (_, _, fall)) = rules
    base = c[3]
    score = 0
    for x in range(width):
        t0, t1, t2, t3, t4 = u0*x, u1*x, u2*x, u3*x, u4*x
        low = max(0, x-fall, -((t0+neg0)//v0), -((t1+neg1)//v1),
                  -((t2+neg2)//v2), -((t3+neg3)//v3), -((t4+neg4)//v4))
        high = min(height-1, x+rise, (hi0-t0)//v0, (hi1-t1)//v1,
                   (hi2-t2)//v2, (hi3-t3)//v3, (hi4-t4)//v4)
        if high < low:
            continue
        weight = base+x
        for y in range(height):
            if y > high:
                break
            if y >= low:
                delta = x-y
                score += delta*delta*(weight+y)
    return score
