"""Whole tiles and exposed trim for square mosaic signs."""


def cases():
    def quote(p, opening, change, batches=False):
        # Charge setup once per design, then tile and trim every copy.
        cents = 0
        for i in range(p["n"]):
            side = opening // p["pitch"]
            copies = i + 1 if batches else 1
            cents += p["setup"] + copies * (side * side * p["tile"] + 4 * side * p["edge"])
            opening += change
        return cents

    prices = {"setup": 950, "tile": 13, "edge": 3}
    fit = dict(prices, n=9, start=197, step=3, pitch=20)
    trim = dict(prices, n=10, base=12, extra=5, drop=5, pitch=20)
    run = dict(prices, n=13, start=262, step=7, pitch=25)

    # The second opening fits ten tiles exactly. Regroup the trim numerator.
    exact = ("sum(setup + tile*((start + step*x)//pitch)**2 + "
             "4*edge*((step*(x+1) + start - step)//pitch) for x in range(n))")
    # A negative partial tile must reduce the base count by a whole tile.
    smaller = ("sum(setup + tile*(base + (extra-drop*x)//pitch)**2 + "
               "4*edge*(base + (extra-x*drop)//pitch) for x in range(n))")
    copies = ("sum(setup + (x+1)*(tile*((start + step*x)//pitch)**2 + "
              "4*edge*((x*step + start)//pitch)) for x in range(n))")

    # An extra millimetre changes the formula even though all nine counts agree.
    offset = exact.replace("start - step", "start - step + 1")
    nested = smaller.replace("//pitch", "//pitch//2")
    quartic = copies.replace("(x+1)", "(x+1)**2")
    return (
        ("Exact fit", exact, fit, quote(fit, 197, 3)),
        ("Shrinking opening", smaller, trim, quote(trim, 245, -5)),
        ("Increasing copies", copies, run, quote(run, 262, 7, True)),
        ("Different trim offset", offset, fit.copy(), None),
        ("Nested division", nested, trim.copy(), None),
        ("Fourth degree", quartic, run.copy(), None),
    )
