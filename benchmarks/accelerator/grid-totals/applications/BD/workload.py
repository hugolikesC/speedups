"""Compare cutting plans for long display flags and short bunting flags.

A synthetic shop cuts x long and y short flags from one strip of cloth.
Each flag starts as its own rectangular blank. One end has a diagonal
seam and uses reinforcing tape along that seam. Trimmings go unused.
The order needs a minimum number of flags across the two designs.

Separate teams finish the designs in parallel. For each feasible plan
the cost is the squared difference in their finishing times, in seconds
squared. The sum measures how much imbalance the available plans allow.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)

    # In millimetres, the strip spans 12k and the two seams run 5k
    # and 9k along the roll. Their lengths are 13k and 15k. Moving a
    # seam out by a perpendicular allowance s shifts its intercept on
    # the roll edge by s times seam length divided by strip span.
    k = rng.randint(16, 24)
    allowance = rng.randint(7, 16)
    tape_long, tape_short = 13*k, 15*k
    # Add that shift to the reach of the farthest finished corner.
    # Each blank consumes a whole number of millimetres of cloth.
    cloth_long = 18*k + rng.randint(10, 45) + (13*allowance + 11)//12
    cloth_short = 11*k + rng.randint(0, 15) + (15*allowance + 11)//12

    # Buy stock for a forecast mix, expressed in hundredths of a flag.
    # A long flag takes more cloth but less tape than a short one.
    long_plan = max(width-1, 0) * rng.randint(45, 66)
    short_plan = max(height-1, 0) * rng.randint(45, 66)
    cloth = (cloth_long*long_plan + cloth_short*short_plan)//100
    tape = (tape_long*long_plan + tape_short*short_plan)//100
    minimum = (long_plan + short_plan)*rng.randint(45, 65)//10000
    rules = ((cloth_long, cloth_short, cloth),
             (tape_long, tape_short, tape),
             (-1, -1, -minimum))

    a = rng.randint(80, 140)
    b = rng.randint(55, 115)
    costs = (0, 0, 0, a*a, -2*a*b, b*b, 0, 0, 0, 0)
    return width, height, rules, costs


def direct(width, height, rules, c):
    """Check the two material stocks and the minimum order for each mix."""
    if not width or not height:
        return 0
    (long_cloth, short_cloth, cloth), (long_tape, short_tape, tape), order = rules
    minimum = -order[2]
    xx, xy, yy = c[3:6]
    total = 0
    for x in range(width):
        cloth_left = cloth - long_cloth*x
        tape_left = tape - long_tape*x
        if cloth_left < 0 or tape_left < 0:
            break
        needed = minimum - x
        base = xx*x*x
        cross = xy*x
        for y in range(height):
            # Once either stock runs out, larger y cannot fit either.
            if short_cloth*y > cloth_left or short_tape*y > tape_left:
                break
            if y >= needed:
                total += base + y*(cross + yy*y)
    return total
