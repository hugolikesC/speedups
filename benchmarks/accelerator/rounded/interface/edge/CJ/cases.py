"""Panel and trim charges for a row of square exhibition stands."""


def cases():
    rates = dict(n=9, width=1900, step=100, pitch=400, setup=2000, panel=800, trim=125)
    cuts = dict(n=9, rows=7, step=125, pitch=400, panel=800, trim=125)
    width = rates["width"]
    rental = daily = 0
    for day in range(1, rates["n"] + 1):
        side = width // rates["pitch"]
        materials = side * side * rates["panel"] + 4 * side * rates["trim"]
        rental += rates["setup"] + materials
        daily += rates["setup"] + day * materials
        width += rates["step"]

    # Count removed panels using positive widths, even for partial cuts.
    remaining = cuts["rows"] * cuts["pitch"]
    credit = 0
    for _ in range(cuts["n"]):
        kept = remaining // cuts["pitch"]
        credit -= (cuts["rows"] ** 2 - kept ** 2) * cuts["panel"]
        credit -= 4 * (cuts["rows"] - kept) * cuts["trim"]
        remaining -= cuts["step"]

    flat = (
        "sum(setup + ((width + step*x)//pitch) * "
        "(4*trim + panel*((x*step + width)//pitch)) for x in range(n))"
    )
    refund = (
        "sum(panel*((rows + ((-step*x)//pitch))**2 - rows**2) "
        "+ 4*trim*((x*(-step))//pitch) for x in range(n))"
    )
    hire = (
        "sum(setup + (x + 1)*(4*trim*((width + step*x)//pitch) "
        "+ panel*((step*(x+1) + width - step)//pitch)**2) for x in range(n))"
    )
    mismatched = flat.replace("x*step", "x*(step-1)")
    quartic = hire.replace("(x + 1)", "(x + 1)**2")
    exponent = hire.replace("**2", "**power")
    return (
        ("Exact panel fits", flat, rates, rental),
        ("Credit for narrower stands", refund, cuts, credit),
        ("One more hire day per stand", hire, rates.copy(), daily),
        ("Unequal width increments", mismatched, rates.copy(), None),
        ("Quartic hire charge", quartic, rates.copy(), None),
        ("Parameter as area exponent", exponent, dict(rates, power=2), None),
    )
