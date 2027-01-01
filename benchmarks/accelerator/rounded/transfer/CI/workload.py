"""Third signed moment of timecode drift during a video transfer.

Compare timestamp-based placement with copying each source frame once or
twice. Both timelines put the slate at zero and include frames before it.
Sum cubed offsets in output frames so large shifts weigh more and early
placements contribute negatively. This is the unnormalized moment about zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Frame counts per 1001 seconds express the rates without decimals.
    source, target = rng.choice(((24000, 25025), (25025, 30000), (30000, 25025)))
    copies = rng.randint(1, 2)
    slate = rng.randint(12, 48)
    a = target * copies
    b = -slate * a
    lead = slate * copies

    # Expand (y - copies*x + lead)^3. The largest lead is 96 frames.
    c = (lead**3, -3 * copies * lead**2, 3 * lead**2,
         3 * copies**2 * lead, -6 * copies * lead, 3 * lead,
         -copies**3, 3 * copies**2, -3 * copies, 1)
    return n, a, b, source, c


def direct(n, a, b, d, c):
    """Compare the two placement rules at each source frame."""
    copies = -c[8] // 3
    lead = c[5] // 3
    total = 0
    for x in range(n):
        # The containing frame starts at or before the timestamp, even
        # before the slate. Truncating toward zero would put it too late.
        placed = (a * x + b) // d
        copied = copies * x - lead
        drift = placed - copied
        total += drift * drift * drift
    return total
