"""Overspray estimates for square parts nested on removable liners.

Each trial increases the liner side by a fixed step in millimetres.
A square cell holds one part with a gap allowance on its right and bottom.
The spray covers the entire unmasked area in a uniform film.
"""

from random import Random as _Random


def examples(seed):
    rng = _Random(seed)
    n = rng.randint(8, 96)
    base = rng.randint(90, 160)
    step = rng.randint(1, 4)
    side = rng.randint(12, 28)
    gap = rng.randint(1, 3)
    pitch = side + gap
    film = rng.randint(10, 30)
    rise = rng.randint(1, 3)
    rim = rng.randint(2, 8)
    target = rng.randint(1000, 4000)

    def job(label, body, **values):
        params = {"n": n, "base": base, "step": step, **values}
        return label, "sum(" + body + " for x in range(n))", params

    return (
        job("Part count", "((base + step*x)//pitch)**2", pitch=pitch),
        job("Exposed liner area",
            "(base + step*x)**2 - side**2*((base + step*x)//pitch)**2",
            side=side, pitch=pitch),

        # Each row has one fewer internal gap than parts. Count only
        # the vertical strips alongside faces, excluding intersections.
        job("Vertical gap area",
            "gap*side*((base + step*x)//pitch)*(((x*step + base)//pitch) - 1)",
            gap=gap, side=side, pitch=pitch),

        # Difference of squares for the border beyond the complete cells.
        # The second count measures both lengths in tenths of a millimetre.
        job("Outer strip area",
            "(base + step*x - pitch*((base + step*x)//pitch)) * "
            "(base + step*x + pitch*((10*base + 10*step*x)//(10*pitch)))",
            pitch=pitch),

        # One square millimetre times one micrometre is one nanolitre.
        job("Overspray volume in nanolitres",
            "(film + rise*x) * ((base + step*x)**2 - "
            "(side * ((step*x + base) // (side + gap)))**2)",
            film=film, rise=rise, side=side, gap=gap),

        # Edge masks leave a smaller usable square for both parts and spray.
        job("Exposed area after masking",
            "((base - 2*rim) + step*x)**2 - "
            "(side * ((base + x*step - 2*rim) // (side + gap)))**2",
            rim=rim, gap=gap, side=side),

        # A double-length liner needs two distinct rounded counts.
        job("Rectangular liner area",
            "2*(base + step*x)**2 - side**2*((base + step*x)//pitch)"
            "*((2*base + 2*step*x)//pitch)",
            side=side, pitch=pitch),

        # Squaring an area deviation produces a degree-four polynomial.
        job("Squared exposure error",
            "((base + step*x)**2 - side**2*((base + step*x)//pitch)**2 "
            "- target)**2",
            target=target, side=side, pitch=pitch),
    )
