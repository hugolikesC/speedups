"""Total basket costs across possible orders at a community market.

The market offers x small baskets and y family baskets, from zero up to
width-1 and height-1 respectively. A supplier delivers apples and bread
rolls for a forecast mix. The stall can repack that stock in other mixes.
Family baskets take proportionally more apples than rolls.

Each size has a minimum share of all baskets, rounded down to a whole
basket. For example, reserving at least floor((x+y)/4) family baskets
means x <= 3*y+3. This lets small orders use just one size.

For each feasible mix, the market considers every split between morning
and afternoon pickup. Only the counts matter. There are x+1 choices for
the morning small count and independently y+1 for the family count.
The afternoon takes the rest. The score sums the cost in cents over all
such orders, the numerator of the mean cost under equal scenario weights.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    apples = rng.randint(2, 4)
    family_apples = 2*apples + rng.randint(1, 3)
    rolls = rng.randint(3, 5)
    family_rolls = rolls + rng.randint(1, 2)

    # Forecast each size at 50 to 65 percent of its capacity, rounding
    # to the nearest basket. Stock is counted in individual pieces.
    small = (max(0, width-1)*rng.randint(50, 65) + 50)//100
    family = (max(0, height-1)*rng.randint(50, 65) + 50)//100
    apple_stock = apples*small + family_apples*family
    roll_stock = rolls*small + family_rolls*family

    # Minimum family and small shares are 1/(k+1) and 1/(j+1).
    k = rng.randint(2, 4)
    j = rng.randint(2, 4)
    rules = ((apples, family_apples, apple_stock),
             (rolls, family_rolls, roll_stock),
             (1, -k, k), (-j, 1, j))

    # Add packaging to the cost of the contents. Expand the two pickup
    # counts times the cost as (x+1)*(y+1)*(s*x+f*y).
    per_apple = rng.randint(20, 55)
    per_roll = rng.randint(25, 60)
    s = apples*per_apple + rolls*per_roll + rng.randint(35, 60)
    f = family_apples*per_apple + family_rolls*per_roll + rng.randint(65, 95)
    costs = (0, s, f, s, s+f, f, 0, s, f, 0)
    return width, height, rules, costs


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    (a, b, apple_stock), (r, t, roll_stock), family_rule, small_rule = rules
    k, j = family_rule[2], small_rule[2]
    small_cost, family_cost = c[1], c[2]
    total = 0
    for x in range(width):
        # x <= k*(y+1) gives y >= floor((x-1)/k). The other share
        # and both stocks cap the family count for this small count.
        low = (x-1)//k
        high = min(j*(x+1), (apple_stock-a*x)//b, (roll_stock-r*x)//t)
        # The small-basket share always permits at least low. Once
        # either stock or the order limit rules it out, larger x fail too.
        if low > high or low >= height:
            break
        # Sum over the x+1 small pickup choices once. Each extra family
        # basket adds the same cost before counting its pickup choices.
        cost = (x+1)*small_cost*x
        increment = (x+1)*family_cost
        for y in range(height):
            if y > high:
                break
            if y >= low:
                total += (y+1)*cost
            cost += increment
    return total
