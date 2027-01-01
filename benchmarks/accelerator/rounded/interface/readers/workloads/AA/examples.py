"""A linen shop cuts full-width tablecloth panels from graded roll lengths.

Each roll is one dye lot. Keep its panels together for packing and supply
any matching sets from that roll alone. Lengths include hem allowances.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    n = rng.randint(8, 64)
    panel = rng.randrange(160, 301, 5)
    step = rng.randrange(5, 31, 5)
    first = rng.randint(2, 5) * panel + rng.choice((-1, 0, rng.randrange(panel)))
    longest = first + (n - 1) * step
    lengths = dict(n=n, first=first, step=step, panel=panel)

    return (
        ("Whole panels",
         "sum((first + step*x)//panel for x in range(n))",
         lengths.copy()),
        ("Cloth cut in centimetres",
         "sum(panel * ((first + step*x)//panel) for x in range(n))",
         lengths.copy()),

        # Each stack gets one sheet of tissue between consecutive panels.
        ("Packing time in seconds",
         "sum(fold * ((first + step*x)//panel) + "
         "insert * (((first + step*x)//panel) - 1) for x in range(n))",
         dict(lengths, fold=rng.randint(15, 45), insert=rng.randint(3, 9))),

        # The sales sheet gives lengths in centimetres. The cutter uses millimetres.
        # The shop receives a fixed credit per centimetre of leftover cloth.
        ("Sales and recovery in cents",
         "sum(price * ((first + x*step)//panel) + credit * "
         "(first + step*x - panel * ((10*first + 10*step*x)//(10*panel))) "
         "for x in range(n))",
         dict(lengths, price=rng.randint(1300, 3600), credit=rng.randint(1, 3))),

        ("Squared deviation from target stack size",
         "sum( ( ((x * step + first) // panel) - target ) ** 2 "
         "for x in range(n) )",
         dict(lengths, target=rng.randint(4, 8))),
        ("Offcut area in square centimetres",
         "sum(-width * (panel * ((longest - x*step)//panel) "
         "- (longest - step*x)) for x in range(n))",
         dict(n=n, longest=longest, step=step, panel=panel,
              width=rng.randrange(130, 181, 5))),

        # Two alternative cut sizes require two distinct rounded lines.
        ("Extra panels for shorter tables",
         "sum((first + step*x)//shorter - (first + step*x)//panel "
         "for x in range(n))",
         dict(lengths, shorter=panel - rng.randrange(10, 41, 5))),

        # A second rounding operation groups whole panels from one dye lot.
        ("Complete matching sets",
         "sum(((first + step*x)//panel)//bundle for x in range(n))",
         dict(lengths, bundle=rng.randint(2, 4))),
    )
