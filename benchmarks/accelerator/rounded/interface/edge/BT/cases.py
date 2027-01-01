"""Grain pickup quotes with a discount for every complete sack."""


def cases():
    # The second pickup fills the second sack exactly. The same sack
    # count appears in both charges, with the operands in a different order.
    grain = dict(n=3, first=49, lot=1, sack=25, km=10, packed=3, loose=5)
    quote = (
        "sum((km+x)*(packed*sack*((first+lot*x)//sack)"
        " + loose*(first+lot*x-sack*((x*lot+first)//sack))) for x in range(n))"
    )
    cost = 0
    for distance, kg in ((10, 49), (11, 50), (12, 51)):
        full, left = divmod(kg, 25)
        cost += distance * (75 * full + 5 * left)

    # A downward scale correction changes the discount on a 100 kg quote.
    # The loads at the last two stops are exactly 75 kg and then 72 kg.
    scale = dict(n=10, km=8, saving=2, sack=25, offset=-1, loss=3)
    change = "sum((km+x)*saving*sack*((offset-loss*x)//sack) for x in range(n))"
    delta = sum((8+x) * 50 * ((99-3*x)//25 - 4) for x in range(10))

    # A handling surcharge per kilometre grows with the square of the load
    # in whole sacks. Adding one kg would leave all six sack counts unchanged.
    load = dict(n=6, route=7, gap=2, fee=3, first=40, lot=10, sack=20)
    units = "((first+lot*x)//sack)"
    rate = "(route+gap*x)*fee"
    handling = f"sum({rate}*{units}**2 for x in range(n))"
    charge = sum((7+2*i) * 3 * k*k for i, k in enumerate((2, 2, 3, 3, 4, 4)))

    mismatch = f"sum({rate}*{units}*((first+lot*x+1)//sack) for x in range(n))"
    quartic = f"sum({rate}*{units}**3 for x in range(n))"
    nested = "sum((km+x)*saving*sack*(((offset-loss*x)//sack)//1) for x in range(n))"
    return (
        ("Full sack boundary", quote, grain, cost),
        ("Discount adjustment", change, scale, delta),
        ("Handling charge", handling, load, charge),
        ("Different offsets", mismatch, load.copy(), None),
        ("Fourth degree", quartic, load.copy(), None),
        ("Nested rounding", nested, scale.copy(), None),
    )
