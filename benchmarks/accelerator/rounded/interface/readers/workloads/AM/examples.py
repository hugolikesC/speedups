"""Stock rental battery banks in rows along a tapered display.

The clear span grows by a fixed number of millimetres per row. One bank
and its holder occupy one pitch. Every row fits at least one bank.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    rack = dict(n=rng.randint(8, 32), span=rng.randint(440, 780),
                gain=rng.randint(8, 22), pitch=rng.randint(70, 98))
    quota = rng.randint(7, 12)

    def job(label, body, **options):
        return label, f"sum({body} for x in range(n))", {**rack, **options}

    banks = "((span + gain*x)//pitch)"
    # The picker uses tenths of a millimetre for its slot coordinates.
    slots = "((10*(span + gain*x))//(10*pitch))"
    return (
        job("Battery banks on display", banks),
        job("Stock mass in grams", f"grams*{banks}", grams=rng.randint(180, 350)),

        # Each bank needs a tag. Adjacent banks share a divider.
        job("Tag and divider cost in cents",
            f"tag*{banks} + divider*({banks} - 1)",
            tag=rng.randint(3, 9), divider=rng.randint(8, 16)),
        # Slot distances from the aisle start at reach and grow by one pitch.
        job("Picker round trips in millimetres",
            f"{slots} * (2*reach + pitch*({banks} - 1))",
            reach=rng.randint(60, 120)),

        job("Squared error in end clearance",
            f"((span - target) + gain*x - pitch*{banks})**2",
            target=rng.randint(10, 35)),
        # Later rows have greater priority in the replenishment plan.
        job("Priority weighted stock error",
            "(x + 1) * (quota - ((span + x * gain) // pitch)) ** 2",
            quota=quota),

        # Two holder sizes require distinct floors. The last job squares
        # both priority and stock deviation, giving degree four.
        job("Extra banks with compact holders",
            f"(span + gain*x)//compact - {banks}", compact=rack["pitch"] - 8),
        job("Squared priority weighted deviation",
            f"((x + 1) * (quota - {banks}))**2", quota=quota),
    )
