"""A stepped sculpture built from upright stacks of laminated wood.

Each block stands on the same base. The height limit falls by a fixed
number of millimetres per block. Fit whole plies under that limit, using
the finished thickness per ply, including its share of the glue line.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    n = rng.randint(12, 36)
    drop = rng.randint(1, 4)
    height = rng.randint(24, 50) + (n - 1) * drop
    ply = rng.randint(4, 7)
    width = rng.randint(42, 56)
    depth = rng.randint(30, 50)

    def job(label, body, **details):
        params = dict(n=n, height=height, drop=drop, ply=ply, **details)
        return label, "sum(" + body + " for x in range(n))", params

    return (
        job("Plies to cut", "(height - drop*x)//ply"),
        job("Glue area in square mm",
            "width*depth*((height - drop*x)//ply - 1)",
            width=width, depth=depth),
        job("Cutting and glue spreading in seconds",
            "cut*((height - drop*x)//ply) + spread*((height - x*drop)//ply - 1)",
            cut=rng.randint(6, 15), spread=rng.randint(4, 10)),
        # The side drawing uses tenths of a millimetre. Exclude both caps.
        job("Vertical faces to seal in square mm",
            "2*ply*(width*((height-drop*x)//ply) + "
            "depth*((10*height-10*drop*x)//(10*ply)))",
            width=width, depth=depth),
        job("Sum of squared height errors in square mm",
            "( (height - drop*x) - ply * ((height + (-drop)*x) // ply) ) ** 2"),
        # Three times the integral of z squared over the wood volume.
        job("Triple second moment about the base in mm to the fifth",
            "width * depth * ( ply * ( (height - (drop*x)) // ply ) ) ** 3",
            width=width, depth=depth),
        # Compare two stock thicknesses. This requires two rounded lines.
        job("Cuts saved with thicker stock",
            "(height-drop*x)//ply - (height-drop*x)//thicker",
            thicker=ply + 1),
        # Losing one mm of width per block raises the degree to four.
        job("Triple second moment with tapering widths",
            "(width-x)*depth*(ply*((height-drop*x)//ply))**3",
            width=width, depth=depth),
    )
