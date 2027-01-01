"""Count print fair plans with an ordered three-card sample display.

There are two lists of designs in priority order. A run takes the first x
spot screen prints and the first y digital color prints. Count each feasible
run together with each choice of three distinct designs for the left,
center and right display slots. Both processes must appear on the display.

Two stands distribute cards. The screen printing stand takes three copies
of each spot design and one of each digital design. The digital stand does
the reverse. Each needs enough handouts, and the screen printing stand has
a fixed tray capacity. The shop also limits the catalog size, the imbalance
between processes and the total bytes in the source images.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    spots = max(0, width - 1)
    colors = max(0, height - 1)
    paired = min(spots, colors)

    # Minimum commitments follow the smaller list. Capacity budgets use
    # the cost of taking both lists in full, in each resource's own units.
    catalog_min = (rng.randint(42, 45) * paired + 99) // 100
    catalog_max = rng.randint(66, 67) * (spots + colors) // 100
    screen_min = (rng.randint(76, 79) * paired + 99) // 100
    digital_min = (rng.randint(76, 79) * paired + 99) // 100
    tray = rng.randint(69, 71) * (3*spots + colors) // 100

    # Each list has a few independently sponsored designs. The remaining
    # count from either process can be at most twice the other count.
    spot_allowance = rng.randint(11, 14) * spots // 100
    color_allowance = rng.randint(11, 14) * colors // 100

    # One byte per pixel for square masks with a central registration
    # pixel, four bytes per pixel for square CMYK images. Odd mask areas
    # leave the denominator 2**22 intact after reducing the slope.
    mask_side = rng.randrange(1537, 1602, 2)
    mask_bytes = mask_side**2
    color_bytes = 4 * 1024**2
    storage = rng.randint(68, 69) * (spots*mask_bytes + colors*color_bytes) // 100

    # On a square grid with maximum count n, both counts between
    # 27% and 62% of n always fit. The catalog limit cuts off at least
    # the whole triangle above x+y = 1.34*n.
    rules = ((-1, -1, -catalog_min), (1, 1, catalog_max),
             (-3, -1, -screen_min), (-1, -3, -digital_min), (3, 1, tray),
             (1, -2, spot_allowance), (-2, 1, color_allowance),
             (mask_bytes, color_bytes, storage))

    # Choose the lone process's slot in three ways. The two possible
    # majorities contribute 3*x*(x-1)*y and 3*x*y*(y-1) displays.
    return width, height, rules, (0, 0, 0, 0, -6, 0, 0, 3, 3, 0)


def direct(width, height, rules, c):
    """Test each run against the per-process limits and count displays."""
    if width < 2 or height < 2:
        return 0
    catalog, limit, screen, digital, tray, spot, color, images = rules
    mask_bytes, color_bytes, storage = images
    # The balance rule can use at most all the digital designs, and the
    # tray needs room for at least one digital card in a mixed display.
    max_spots = min(2*(height-1) + spot[2], (tray[2]-1)//3)
    total = 0
    for x in range(width):
        if x > max_spots:
            break
        # For this many spot designs, each policy sets a minimum or
        # maximum digital count. Count only runs containing both kinds.
        if x == 0:
            continue
        first = max(1, -catalog[2] - x, -screen[2] - 3*x,
                    (-digital[2] - x + 2)//3, (x - spot[2] + 1)//2)
        last = min(height-1, limit[2] - x, tray[2] - 3*x, 2*x + color[2],
                   (storage - mask_bytes*x)//color_bytes)
        if first > last:
            continue
        linear = x * (c[7]*x + c[4])
        quadratic = c[8]*x
        for y in range(height):
            if y < first:
                continue
            if y > last:
                break
            total += y * (linear + quadratic*y)
    return total
