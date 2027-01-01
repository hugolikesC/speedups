"""Rounded corner cuts and usable tray volumes in cubic millimetres."""


def cases():
    # A one-metre square starts exactly at the linear coefficient limit.
    cut = "((rise*x + start)//pitch)"
    height = "((start + x*rise)//pitch)"
    edge = f"(side + 2*x - 2*{cut})"
    square = f"sum({edge}**2 * {height} for x in range(n))"
    p = {"n": 8, "side": 1000, "rise": 3, "start": 14, "pitch": 4}
    first = 0
    for i in range(8):
        h = (14 + 3 * i) // 4
        first += h * (1000 + 2 * (i - h))**2

    # Expand the volume. The one-step advance plus bias gives the
    # same height because bias + rise equals start.
    expanded = (
        "sum((length + x)*(width + 2*x)*((rise*x + start)//pitch)"
        " - 2*(length + width + 3*x)*((rise*(x+1) + bias)//pitch)**2"
        " + 4*((start - (-rise)*x)//pitch)**3 for x in range(n))"
    )
    q = {"n": 11, "length": 190, "width": 106, "rise": 3,
         "start": 30, "bias": 27, "pitch": 7}
    second = 0
    for i in range(11):
        h = (30 + 3 * i) // 7
        second += (190 + i - 2*h) * (106 + 2*i - 2*h) * h

    # The correction crosses zero. Shift the reference inside the
    # division for a separate check using only positive numerators.
    signed = (
        "sum((side - 2*(base + ((offset - fall*x)//pitch)))**2"
        " * (base + ((-fall*x + offset)//pitch)) for x in range(n))"
    )
    r = {"n": 11, "side": 130, "base": 11, "offset": 5, "fall": 3, "pitch": 4}
    third = 0
    for i in range(11):
        h = (49 - 3 * i) // 4
        third += h * (130 - 2*h)**2

    # The two slopes produce the same cuts for all five samples.
    slopes = square.replace("x*rise", "x*(rise + 1)")
    same = dict(p, n=5, start=40, pitch=20)
    exponent = square.replace("**2", "**degree")
    # The extra square millimetre raises the y coefficient to 1000001.
    excess = f"sum(({edge}**2 + 1) * {height} for x in range(n))"
    return (
        ("Square blanks", square, p, first),
        ("Regrouped cuts", expanded, q, second),
        ("Decreasing wall height", signed, r, third),
        ("Different slopes", slopes, same, None),
        ("Parameter exponent", exponent, dict(p, degree=2), None),
        ("Excess coefficient", excess, dict(p), None),
    )
