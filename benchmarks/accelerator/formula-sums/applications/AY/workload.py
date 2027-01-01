"""Paper area for a sample book of open-top pockets.

Each sample comes from the corner of a fresh n by h centimetre sheet.
Two perpendicular cuts meet at the opposite corner of the pocket. The
width and height are whole centimetres, starting at one. The two cuts
share a travel allowance. A separate strip of tape must cover the bottom
and both sides to attach the pocket to the page.

The sample book includes one of each feasible size. The sum counts
square centimetres of paper in those pockets, excluding offcuts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Set the sample allowances relative to the long side of the sheet.
    # Reserve enough for a one-centimetre square on very small stock.
    span = max(n, h)
    travel = max(2, span*rng.randint(62, 72)//100)
    tape = max(3, span*rng.randint(82, 96)//100)
    # x and y count centimetres beyond the first on each axis.
    source = ("sum((x + 1) * (y + 1) for x in range(n) for y in range(h) "
              "if x + y + 2 <= travel and x + 2 * y + 3 <= tape)")
    return source, {"n": n, "h": h, "travel": travel, "tape": tape}


def direct(params):
    n, h = params["n"], params["h"]
    travel, tape = params["travel"], params["tape"]
    if not n or not h:
        return 0
    heights = range(1, h+1)
    total = 0
    for width in range(1, n+1):
        for height in heights:
            length = width + height
            # Taller pockets only require more travel and tape.
            if length > travel or length + height > tape:
                break
            total += width * height
    return total
