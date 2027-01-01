"""Score possible batches of small and large clay ornaments for a craft shop.

A batch uses x small and y large ornaments. Width and height include the
zero choices. The shop limits clay in grams and packing time in seconds.
Each shipment must meet a minimum count and a target range of small pieces
per four large pieces, with one small piece of tolerance at either end.

All pieces are ready together. The packer boxes the small ornaments first,
then changes to large cartons. Each ornament contributes its mass times
the square of the seconds until it is boxed. This gives extra weight to
heavy pieces left waiting. The result sums the scores over all feasible
batches in this synthetic planning grid, in grams times seconds squared.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    small = rng.randint(18, 26)
    large = rng.randint(74, 96)
    quick = 6 * rng.randint(2, 4)
    slow = quick + 6 * rng.randint(1, 3)

    # Reserve supplies and staff for a planned mix, allowing substitutions
    # within those budgets. The large pieces use proportionally more clay
    # than time, so the two limits constrain different mixes.
    x_cap = max(0, width-1)
    y_cap = max(0, height-1)
    plan_x = rng.randint(74, 88) * x_cap
    plan_y = rng.randint(48, 60) * y_cap
    grams = (small*plan_x + large*plan_y) // 100
    seconds = (quick*plan_x + slow*plan_y) // 100
    minimum = max(1, (rng.randint(15, 30)*min(x_cap, y_cap) + 99) // 100)
    low = rng.randint(2, 4)
    high = rng.randint(10, 14)
    rules = ((small, large, grams), (quick, slow, seconds),
             (-1, -1, -minimum), (-4, low, 4), (4, -high, 4))

    # Completion times are quick*i for i=1..x and quick*x+slow*j for
    # j=1..y. Summing the squares introduces cubic terms. The packing
    # durations are multiples of six, so all coefficients are integral.
    a = small * quick**2
    b = large * slow**2
    cross = large * quick * slow
    c = (0, a//6, b//6, a//2, cross, b//2,
         a//3, large*quick**2, cross, b//3)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Check shipment, assortment and resource limits for each mix."""
    if not width or not height:
        return 0
    stock, shift, order, lower, upper = rules
    small, large, grams = stock
    quick, slow, seconds = shift
    minimum = -order[2]
    low, high = lower[1], -upper[1]
    small_factor, large_factor = c[1], c[2]
    # Even the largest available y cannot balance x beyond this point.
    last_small = (upper[2] + high*(height-1)) // upper[0]
    total = 0
    for x in range(width):
        if x > last_small:
            break
        # For a fixed small batch, each rule sets one end of the
        # permitted large count. Round lower bounds up and upper ones down.
        first = max(0, minimum-x, (upper[0]*x-upper[2]+high-1)//high)
        last = min(height-1, (grams-small*x)//large, (seconds-quick*x)//slow,
                   (lower[2]-lower[0]*x)//low)
        if first > last:
            continue
        small_score = small_factor*x*(x+1)*(2*x+1)
        # Every large piece waits for the entire small batch first.
        delay_squared = c[7]*x*x
        cross = c[4]*x
        for y in range(height):
            if y < first:
                continue
            if y > last:
                break
            large_score = y*(delay_squared + (y+1)*(cross+large_factor*(2*y+1)))
            total += small_score + large_score
    return total
