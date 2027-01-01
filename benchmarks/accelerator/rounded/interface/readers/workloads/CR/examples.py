"""Decorative facing strips for increasingly long beams in a tapered hall.

Lengths are whole centimetres. Each beam gets its own matching strips.
Only the last strip is shortened, and offcuts stay with that beam.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    stock = rng.choice((120, 150, 180, 210, 240))
    layout = dict(n=rng.randint(8, 48), first=rng.randint(210, 390),
                  rise=rng.randint(2, 8), stock=stock)

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", layout | extra

    return (
        job("strips", "(first + rise*x + stock - 1)//stock"),
        job("offcuts", "stock*((first+rise*x+stock-1)//stock) - (first+rise*x)"),

        # Buy one cover per joint, one fewer than the strip count.
        job("materials",
            "price*((first+rise*x+stock-1)//stock)"
            " + cover*((stock+first-1+x*rise)//stock - 1)",
            price=rng.randint(450, 1800), cover=rng.randint(35, 140)),

        # One outward trip per strip and no return after the last trip.
        # The cutting list gives the same joint calculation in millimetres.
        job("travel",
            "(door + gap*x) * (1 + (10*(first + rise*x - 1))//(10*stock)"
            " + (x*rise + first - 1)//stock)",
            door=rng.randint(130, 350), gap=rng.randint(45, 110)),

        # Score the last piece against a preferred length. A complete
        # final strip contributes its full length even on an exact fit.
        job("end balance",
            "((first + x*rise) - stock*((first - 1 + rise*x)//stock)"
            " + (-target))**2",
            target=stock//2),

        # Seal all four long sides and both ends of each cut piece.
        job("sealed area",
            "2 * ( (face + thick) * (first + rise * x)"
            " + (face * thick) * (1 + ((first + x * rise - 1) // stock)) )",
            face=rng.randint(9, 21), thick=rng.randint(1, 3)),

        # Two different stock lengths require two different rounded lines.
        job("with backing",
            "(first+rise*x+stock-1)//stock + (first+rise*x+back-1)//back",
            back=stock+60),

        # A fourth-power penalty for deviating from the desired joint count.
        job("joint penalty", "((((first+rise*x-1)//stock) - goal)**2)**2",
            goal=rng.randint(1, 3)),
    )
