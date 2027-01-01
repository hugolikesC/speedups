"""Plan terracotta tile deliveries, one order per successive distance band.

Each order grows by a fixed number of cartons. Even a partly filled pallet
needs its own position because different customers never share a pallet.
"""

from random import Random


def examples(seed):
    draw = Random(seed)
    order = dict(n=draw.randint(8, 96), first=draw.randint(18, 72),
                 gain=draw.randint(1, 4), slots=draw.choice((24, 30, 36, 40)))

    def job(label, body, **rates):
        return label, f"sum({body} for x in range(n))", dict(order, **rates)

    cartons = "(first + gain*x)"
    pallets = "((first + gain*x + slots - 1)//slots)"
    loads = "((slots - 1 + x*gain + first) // slots)"
    empty = f"(slots*{loads} - {cartons})"
    # The dispatch sheet also counts in individual tiles. Convert both
    # the adjusted order size and pallet capacity at the same carton rate.
    by_tile = "((tiles*(first + gain*x + slots - 1))//(tiles*slots))"

    return (
        job("Pallet count", pallets),
        job("Unused carton spaces", empty),
        job("Wrap and filler cents", f"wrap*{pallets} + filler*{empty}",
            wrap=draw.randint(70, 155), filler=draw.randint(2, 8)),
        # Pallet j is dock + j*pitch metres away. Each trip returns empty.
        job("Forklift metres", f"{pallets} * (2*dock + pitch*({by_tile} - 1))",
            dock=draw.randint(4, 15), pitch=draw.randint(2, 4), tiles=draw.randint(4, 10)),
        job("Loaded kilogram kilometres",
            f"(km + gap*x) * (mass*{cartons} + tare*( (first - 1 + slots + x*gain) // slots ))",
            km=draw.randint(5, 20), gap=draw.randint(1, 4),
            mass=draw.randint(12, 21), tare=draw.randint(18, 25)),
        # Penalize large gaps more heavily, then weight by the delivery band.
        job("Gap score by band", f"(x + 1) * (-first - gain*x + slots*{pallets})**2"),

        # Comparing two capacities needs distinct rounded lines. Squaring
        # the whole band-weighted gap instead gives a fourth-degree cost.
        job("Pallets saved with larger bases",
            f"{pallets} - ((first + gain*x + larger - 1)//larger)",
            larger=order["slots"] + 6),
        job("Squared travel exposure", f"((x + 1) * {empty})**2"),
    )
