"""Count RGB channel writes for progress proofs of square mosaics.

Each design starts with a center tile, adds x amber rings, then adds y
blue rings. A radial sample has one chip of each ring, excluding the
center. Under each of three lights the designer limits both total
response and the difference between the two colors. The target sample
uses the middle counts in the catalog. Tolerances are in thousandths
of the full response span for that light.

One proof shows the center alone. Each additional ring gets a new proof
of the entire mosaic so far. The two glazes and the center stamp can
require different numbers of RGB drawing passes.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Amber-biased and blue-biased lights have simple integer gains.
    # Near-neutral light uses a calibrated amber gain in units of 2^-20.
    # Its odd numerator retains the full denominator after reduction.
    scale = 1 << 20
    gain = scale + rng.randrange(-16383, 16384, 2)
    # With equal spans the biased lights bound the axes and the
    # neutral light trims the diagonals. For instance, deviations of
    # 34% and 8% of the span violate only the amber total. At 24%
    # on both axes only the neutral total fails. Changing signs also
    # exercises the lower limits and the color differences.
    rules = []
    for u, v, band in ((3, 1, 250), (1, 3, 250), (gain, scale, 225)):
        span = u*max(width-1, 0) + v*max(height-1, 0)
        for signed in (v, -v):
            target = u*(width//2) + signed*(height//2)
            margin = span*rng.randint(band-3, band+3)//1000
            rules.append((u, signed, target+margin))
            rules.append((-u, -signed, margin-target))

    # Ring r adds 8*r tiles. The first x rings together contain
    # 4*x*(x+1) tiles. Across their build stages and the following y
    # proofs, the amber channel writes are
    # 4*a*x*(x+1)*(x+2) + 12*a*x*(x+1)*y, where a counts RGB passes.
    # Blue ring j adds 8*(x+j) tiles. Its color contributes a total
    # of 4*b*y*(y+1)*(y+2) + 12*b*x*y*(y+1) for b passes.
    z = 3*rng.randint(1, 2)
    a = rng.randint(1, 3)
    b = rng.randint(3, 6)
    cost = (z, z+8*a, z+8*b, 12*a, 12*(a+b), 12*b,
            4*a, 12*a, 12*b, 4*b)
    return width, height, tuple(rules), cost


def direct(width, height, rules, c):
    """Clip the permitted blue counts once per amber count."""
    if not width or not height:
        return 0
    # Each light gives the upper and negated lower bounds for its
    # total (hi, lo), then for its amber-minus-blue reading (pos, neg).
    (ahi, alo, apos, aneg, bhi, blo, bpos, bneg,
     nhi, nlo, npos, nneg) = (rule[2] for rule in rules)
    gain, scale, _ = rules[8]
    # The pure cubic terms give four times each glaze's pass count.
    center, amber, blue = c[0], c[6], c[9]
    total = 0
    for x in range(width):
        warm = 3*x
        neutral = gain*x
        # The lower limits on y are ceilings, so round their negatives
        # down before taking the tightest bound.
        first = -min(alo+warm, apos-warm, (blo+x)//3, (bpos-x)//3,
                     (nlo+neutral)//scale, (npos-neutral)//scale)
        last = min(ahi-warm, aneg+warm, (bhi-x)//3, (bneg+x)//3,
                   (nhi-neutral)//scale, (nneg+neutral)//scale)
        if first > last or last < 0 or first >= height:
            continue
        # Collect the stages by powers of the blue ring count.
        fixed = (x+1)*(center+amber*x*(x+2))
        linear = center+amber*warm*(x+1)+blue*(warm+2)
        square = 3*blue*(x+1)
        for y in range(height):
            if first <= y <= last:
                total += fixed+y*(linear+y*(square+blue*y))
    return total
