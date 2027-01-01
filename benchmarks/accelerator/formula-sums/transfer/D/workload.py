"""Total separation of postcard pairs across candidate shop displays.

Copies of a landscape design sit to the left of a divider and copies of a
portrait design to its right. The shop has n and h copies respectively.
One copy of each goes in a fixed holder. Each extra copy x or y needs a
clip. The two runs must fill a minimum width, excluding the divider, and
neither may be more than a given multiple of the other in width.

A holder occupies three modules for landscape or two for portrait. A
module is twice halfstep millimeters wide. For each arrangement, compare
every landscape card with every portrait card. The mean center separation
is the divider gap plus half the combined run width. Multiplying by the
number of pairs gives their total separation in millimeters.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Budget clips from the mean extra stock. Base the minimum number
    # of occupied modules on the smaller supply so short runs still fit.
    extras = (max(0, n - 1) + max(0, h - 1)) // 2
    smaller = min(n, h)
    clips = extras - extras // rng.randint(5, 9)
    fill = smaller - smaller // rng.randint(2, 5)
    params = dict(n=n, h=h, clips=clips, fill=fill, ratio=rng.randint(2, 3),
                  gap=rng.randint(12, 45), halfstep=rng.randint(25, 27))
    source = ("sum((x + 1) * (y + 1) * (gap + halfstep * (3 * (x + 1) + 2 * (y + 1))) "
              "for x in range(n) for y in range(h) "
              "if (x + y <= clips) and (3 * (x + 1) + 2 * (y + 1) >= fill) "
              "and (3 * (x + 1) <= ratio * 2 * (y + 1)) "
              "and (2 * (y + 1) <= ratio * 3 * (x + 1)))")
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    clips, fill, ratio = params["clips"], params["fill"], params["ratio"]
    gap, halfstep = params["gap"], params["halfstep"]
    if not h:
        return 0
    maxleft = ratio * 2 * h
    total = 0
    for x in range(n):
        spare = clips - x
        landscape = x + 1
        left = 3 * landscape
        # Beyond these limits even all the portrait cards cannot help.
        if spare < 0 or left > maxleft:
            break
        limit = ratio * left
        for y in range(h):
            portrait = y + 1
            right = 2 * portrait
            if y > spare or right > limit:
                break
            width = left + right
            if width >= fill and left <= ratio * right:
                total += landscape * portrait * (gap + halfstep * width)
    return total
