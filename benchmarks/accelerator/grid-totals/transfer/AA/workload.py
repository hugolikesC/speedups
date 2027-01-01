"""Budget dense image transforms for a catalog of bounding box sizes.

A preview tool can render a rectangular graphic at six tilt angles.
The grid pairs pixel widths W = x+1 with pixel heights H = y+1. At an
angle with cosine u/d and sine v/d the horizontal bounding span is
(u*W + v*H)/d pixels. All six spans must fit a preview pane. The graphic
must also fill a minimum span at both extreme angles for legibility.
These two minima cover the intermediate angles by concavity of the span.

The pane is sized from the smaller available dimension, so transposing
the catalog preserves the policy. Integer right triangles give exact
projections. We round the pane and legibility limits down to pixels and
compare the projected spans without rounding, including exact fits.
On a square catalog of side N >= 128 all dimensions from N/5 to N/2
fit because even the diagonal is shorter than the pane. The extreme
angles bound either dimension by 113/112 times the pane width.

For each admitted size the tool applies a dense separable transform
once per color plane. Each pixel uses W multiply-adds in the row pass
and H in the column pass. Sum these counts over all admitted sizes.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    side = min(width, height)
    pane = max(2, side*rng.randint(79, 90)//100)
    minimum = max(1, side*rng.randint(12, 17)//100)
    planes = rng.choice((1, 3, 4))

    # The central angle uses a primitive right triangle. An odd m is
    # coprime to 1024, so gcd(u,v) = 1 and v exceeds six million.
    m = rng.randrange(3009, 3136, 2)
    u, v, d = m*m - 1024**2, 2048*m, m*m + 1024**2

    # Move the one-based size offsets to the right of each inequality.
    edge = 113*pane - 127
    middle = 13*pane - 17
    inner = d*pane - u - v
    small = 127 - 113*minimum
    rules = ((112, 15, edge), (12, 5, middle), (u, v, inner),
             (v, u, inner), (5, 12, middle), (15, 112, edge),
             (-112, -15, small), (-15, -112, small))

    # planes * (x+1)*(y+1)*(x+y+2)
    p = planes
    cost = (2*p, 3*p, 3*p, p, 4*p, p, 0, p, p, 0)
    return width, height, rules, cost


def direct(width, height, rules, c):
    """Check the inclusive pixel height limits for each candidate width."""
    if not width or not height:
        return 0
    (a, b, far1), (a2, b2, far2), (u, v, far3) = rules[:3]
    far4, far5, far6 = rules[3][2], rules[4][2], rules[5][2]
    near1, near2 = rules[6][2], rules[7][2]
    total = 0
    for x in range(width):
        # Complementary angles exchange the two projection factors.
        high = min((far1-a*x)//b, (far6-b*x)//a,
                   (far2-a2*x)//b2, (far5-b2*x)//a2,
                   (far3-u*x)//v, (far4-v*x)//u)
        if high < 0:
            break
        low = max(-((near1+a*x)//b), -((near2+b*x)//a))
        if low > high or low >= height:
            continue
        w = x+1
        for y in range(height):
            if y > high:
                break
            if y >= low:
                h = y+1
                total += w*h*(w+h)
    return c[7]*total
