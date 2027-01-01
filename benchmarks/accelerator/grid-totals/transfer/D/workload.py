"""Preview work for horizontal crop moves in a simulated ten-second shot.

Stabilization leaves different pan ranges at the two ends. The grid axes
list the allowed starting and finishing left edges x and y in pixels.
The editor moves the crop linearly between these offsets. At five marked
frames it must contain a moving prop. As the prop comes closer and then
recedes, the spare space on either side is smallest near mid-shot.
The crop that centres the prop follows a straight path from start to
end. Changing the pan speed tilts the path relative to that reference,
so different frames can limit how far the crop may shift.

Add preview points over all moves that pass the five framing checks. This
model charges for horizontal texture and for motion. It does not test
intermediate frames or predict elapsed render time.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    duration = 10_000_000  # microseconds
    fps = rng.choice((24, 30))
    half_frame = (500_000 + fps//2)//fps
    start_range, end_range = max(0, width-1), max(0, height-1)
    start = start_range * rng.randint(41, 59) // 100
    end = end_range * rng.randint(41, 59) // 100

    # Framing tolerance in percent of the mean pan range. Use a quadratic
    # profile for the change from the middle to either end of the shot.
    middle = rng.randint(18, 22)
    extra = rng.randint(12, 15)
    scale = duration * duration
    rules = []
    for second in (1, 3, 5, 7, 9):
        # Sample at the centre of the first frame starting at this mark.
        # The rounded half-frame is 20,833 or 16,667 microseconds. All
        # five times are coprime to the duration and exceed one million.
        t = second*1_000_000 + half_frame
        u = duration-t
        centre = u*start + t*end
        profile = middle*scale + extra*(2*t-duration)**2
        pixels = ((start_range+end_range)*profile + 100*scale)//(200*scale)
        spare = pixels * duration
        rules.append((u, t, centre+spare))
        rules.append((-u, -t, spare-centre))

    # Detail rises by 2*g points per pixel toward the right. Its average
    # along a move is base+g*(x+y). Multiply by 1+(x-y)^2 to charge for
    # displacement while retaining the cost of a stationary crop.
    base = rng.randint(20, 80)
    g = rng.randint(1, 4)
    c = (base, g, g, base, -2*base, base, g, -g, -g, g)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Check the five framing windows and score each admissible pan."""
    if not width or not height:
        return 0
    ((a0, b0, h0), (_, _, l0), (a1, b1, h1), (_, _, l1),
     (a2, b2, h2), (_, _, l2), (a3, b3, h3), (_, _, l3),
     (a4, b4, h4), (_, _, l4)) = rules
    base, g = c[0], c[1]
    total = 0
    for x in range(width):
        p0, p1, p2, p3, p4 = a0*x, a1*x, a2*x, a3*x, a4*x
        # A lower rule gives -b*y <= l+a*x. Negate the smallest
        # bound on -y to round inward even at subpixel crossings.
        first = -min(0, (l0+p0)//b0, (l1+p1)//b1, (l2+p2)//b2,
                     (l3+p3)//b3, (l4+p4)//b4)
        last = min(height-1, (h0-p0)//b0, (h1-p1)//b1, (h2-p2)//b2,
                   (h3-p3)//b3, (h4-p4)//b4)
        if first > last:
            continue
        # Start at y=first and advance the two factors by a pixel.
        distance = x-first
        detail = base + g*(x+first)
        span = last-first
        for step in range(height):
            if step > span:
                break
            total += detail * (1 + distance*distance)
            distance -= 1
            detail += g
    return total
