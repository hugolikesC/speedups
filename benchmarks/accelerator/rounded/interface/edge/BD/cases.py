"""Ice tray quotes, holding charges and signed cancellation credits."""


def cases():
    # The first order needs exactly one tray, including two spare cubes.
    exact = ("sum(van + wrap*(packs+x) + freeze*(1 + "
             "(2*(packs+x)+spares-1)//slots) for x in range(n))")
    order = dict(n=14, van=720, wrap=7, packs=5, freeze=143, spares=2, slots=12)
    quote = 0
    for packs in range(5, 19):
        full, loose = divmod(2*packs + 2, 12)
        quote += 720 + 7*packs + 143*(full + (loose != 0))

    # Each tray after the first incurs six cents per tray ahead of it.
    # Both spellings produce the same numerator since 2*9 + 12 - 1 = 29.
    holding = ("sum(((offset+x+x)//slots) * (freeze + half * "
               "(((2*(x+packs)+slots-1)//(+slots))-1)) for x in range(n))")
    queue = dict(n=11, offset=29, slots=12, freeze=96, half=3, packs=9)
    stored = 0
    for packs in range(9, 20):
        for prior in range(0, 2*packs, 12):
            stored += 96 + 6*(prior//12)

    # Negative floor gives a credit for every started tray.
    credit = ("sum(rate*((-2*(packs-x)-spares)//slots) "
              "- wrap*(packs-x) for x in range(n))")
    returns = dict(n=10, rate=125, packs=12, spares=2, slots=10, wrap=4)
    refund = -sum(125*((2*p+11)//10) + 4*p for p in range(12, 2, -1))

    return (
        ("Full tray ties", exact, order, quote),
        ("Equivalent tray counts", holding, queue, stored),
        ("Cancelled packs", credit, returns, refund),
        ("Different slopes coincide",
         "sum((13+2*x)//12 + (13+3*x)//12 for x in range(n))", {"n": 4}, None),
        ("Parameter as exponent",
         "sum(((2*x+17)//12)**power for x in range(n))", {"n": 7, "power": 2}, None),
        ("Quartic handling",
         "sum((x+1)**2 * ((2*x+17)//12)**2 for x in range(n))", {"n": 8}, None),
    )
