"""Budget a gift shop's catalog image promotion in cents.

Starting with the second release, the shop adds one box, one ribbon
and one gift tag each week. A studio renders every combination against
the week's new backdrop. Tags are monochrome, so one color proof per
box and ribbon pair covers every tag.

The sponsor offers a lower price per image for any week when all the
proofs fit its quota. The quota grows at a fixed rate while the number
of pairs grows quadratically.
"""

from random import Random


SOURCE = (
    "sum((((boxes + x) * (ribbons + x)) * ((tags + x) * promo)) "
    "if ((boxes + x) * (ribbons + x)) <= (opening + (weekly * x)) "
    "else (((boxes + x) * (ribbons + x)) * ((tags + x) * regular)) "
    "for x in range(n))"
)


def generate(seed, n, h):
    """Plan n weekly releases, starting at week index zero."""
    rng = Random(seed)
    boxes = rng.randint(6, 14)
    ribbons = rng.randint(5, 13)
    tags = rng.randint(4, 11)
    promo = rng.randint(12, 24)
    regular = promo + rng.randint(7, 16)

    # Fund roughly the first half of the campaign. At release x the
    # pair count has grown by x*(boxes+ribbons+x) since launch.
    # Set the weekly increase to cover that growth through x=k-1.
    # At x=k the gap is k proofs, more than the opening margin.
    k = max(1, n//2 + n%2 + rng.randint(-1, 1)*(n//25))
    opening = boxes*ribbons + min(k-1, rng.randint(1, 8))
    weekly = boxes+ribbons+k-1
    return SOURCE, {
        "n": n,
        "boxes": boxes,
        "ribbons": ribbons,
        "tags": tags,
        "opening": opening,
        "weekly": weekly,
        "promo": promo,
        "regular": regular,
    }


def direct(params):
    """Total the price of the weekly image orders."""
    n = params["n"]
    boxes, ribbons, tags = params["boxes"], params["ribbons"], params["tags"]
    opening, weekly = params["opening"], params["weekly"]
    promo, regular = params["promo"], params["regular"]
    total = 0
    for x in range(n):
        pairs = (boxes+x)*(ribbons+x)
        images = pairs*(tags+x)
        if pairs <= opening + weekly*x:
            total += images*promo
        else:
            total += images*regular
    return total
