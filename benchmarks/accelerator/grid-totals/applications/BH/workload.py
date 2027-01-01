"""Total mass of a display catalogue with one sample of each allowed size.

A rectangular sample has outer dimensions W = x+1 and H = y+1 in
decimetres. The template sets inclusive lower and upper limits on W/H.
Each sample gets its own rail allowance for the two horizontal and two
vertical edges. The allowance is a fraction of the perimeter of the
largest blank, with a minimum of four decimetres for a one-unit square.

The synthetic bill of materials counts a full rectangular sheet in grams
per square decimetre, rails in grams per decimetre and four corner clips.
It ignores cutting waste. The answer is the sum in grams across sizes.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    low_num, low_den = rng.choice(((1, 1), (11, 10), (6, 5), (5, 4)))
    high_num, high_den = rng.choice(((2, 1), (7, 3), (12, 5), (5, 2)))
    allowance = max(4, 2*(width + height)*rng.randint(72, 84)//100)
    # Cross multiply the ratios, then shift each dimension by one.
    rules = (
        (-low_den, low_num, low_den - low_num),
        (high_den, -high_num, high_num - high_den),
        (2, 2, allowance - 4),
    )

    sheet = rng.randint(25, 65)
    rail = rng.randint(15, 40)
    clip = rng.randint(5, 15)
    # Expand sheet*W*H + 2*rail*(W+H) + 4*clip.
    base = sheet + 4*rail + 4*clip
    edge = sheet + 2*rail
    costs = (base, edge, edge, 0, sheet, 0, 0, 0, 0, 0)
    return width, height, rules, costs


def direct(width, height, rules, c):
    """Check each width's allowed height interval and weigh each sample."""
    if not width or not height:
        return 0
    (u, v, lower), (p, q, upper), (a, b, stock) = rules
    base, horizontal, vertical, _, sheet = c[:5]
    grams = 0
    for x in range(width):
        # The upper aspect ratio sets a minimum height. Use a ceiling
        # so a sample on the exact ratio boundary is included.
        first = -((upper - p*x) // (-q))
        rail_limit = (stock - a*x) // b
        if first >= height or first > rail_limit:
            # Wider samples need at least this height and have less rail.
            break
        last = min(height-1, rail_limit, (lower - u*x) // v)
        if first > last:
            continue
        gain = vertical + sheet*x
        mass = base + horizontal*x + first*gain
        # Start at the first permitted height. Each extra decimetre
        # adds one row of sheet and two lengths of vertical rail.
        count = last-first+1
        for offset in range(height):
            if offset == count:
                break
            grams += mass
            mass += gain
    return grams
