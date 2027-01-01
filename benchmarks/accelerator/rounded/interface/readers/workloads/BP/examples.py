"""Fit horizontal courses of acoustic panels on a wall narrowing upward.

Course x has clear width span - taper*x in centimetres. Each pair of
neighbours shares a gap, with no gap outside the first and last panels.
The fitter centres the row and cuts side trims for any remaining width.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    n = rng.randint(8, 20)
    face = rng.choice((30, 45, 60))
    gap = rng.choice((1, 2))
    taper = rng.randint(1, 8)
    pitch = face + gap
    # Some top courses fit exactly. Others leave a partial panel width.
    spare = rng.choice((0, rng.randrange(pitch)))
    top = rng.randint(4, 8) * pitch - gap + spare
    span = top + (n - 1) * taper
    layout = dict(n=n, span=span, taper=taper, face=face, gap=gap)

    def job(label, body, **details):
        return label, f"sum({body} for x in range(n))", {**layout, **details}

    panels = "((span - taper*x + gap)//(face + gap))"
    # The clip supplier specifies pitch in millimetres. The joiner count
    # uses the wall plan in centimetres and omits the two outer edges.
    panels_mm = "((10*(span - taper*x) + gap_mm)//pitch_mm)"
    return (
        job("Full panels", panels),
        job("Joint length in cm", f"height * ({panels} - 1)",
            height=rng.choice((25, 30, 40))),
        job("Combined side trim in cm",
            f"span - taper*x - face*{panels} - gap*({panels} - 1)"),
        job("Clips and joiners in cents",
            f"4*clip*{panels_mm} + joiner*({panels} - 1)",
            gap_mm=10 * gap, pitch_mm=10 * pitch,
            clip=rng.randint(15, 65), joiner=rng.randint(45, 170)),
        # Compare both side trims together with twice the design margin.
        job("Squared trim errors in square cm",
            f"((span + gap - taper*x) - ((face + gap)*{panels} + 2*margin))**2",
            margin=rng.randint(3, 12)),
        job("Panel fitting time in seconds",
            " (fit + lift*x) * ( (span + gap + (-taper)*x) // (face + gap) ) ",
            fit=rng.randint(90, 210), lift=rng.randint(3, 10)),
        # Counting stock rails requires a different rounded line.
        job("Panels and rail pieces to carry",
            f"{panels} + (span - taper*x + rail - 1)//rail",
            rail=rng.choice((180, 240, 300))),
        # Allow four clips per panel and issue whole packs to each course.
        job("Clip packs issued by course",
            f"(4*{panels} + pack - 1)//pack",
            pack=rng.choice((10, 12, 20))),
    )
