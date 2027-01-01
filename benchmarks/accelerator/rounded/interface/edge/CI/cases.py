"""Warehouse shift quotes for increasing pallet counts."""


def cases():
    """Count shifts from the leftover minutes on each quote."""
    def quotes(p, power):
        total = 0
        for pallets in range(p["n"]):
            work = p["setup"] + pallets * p["minutes"]
            full, leftover = divmod(work, p["shift"])
            shifts = full + (leftover != 0)
            price = p["rate"] + pallets * p.get("rent", 0)
            price += p.get("rise", 0) * (shifts - 1)**power
            total += shifts * price + p.get("credit", 0)
        return total

    ties = dict(n=17, setup=300, minutes=30, shift=360, rate=24500, rent=28, rise=85)
    signed = dict(n=8, setup=442, minutes=19, shift=480, rate=23800, rent=30, credit=-2400)
    tier = dict(n=36, setup=345, minutes=36, shift=360, hours=6, rate=25000, rise=110)
    cubic = (
        "sum((rate+rise*((setup-1+x*minutes)//shift)**2)"
        "*(1+(minutes*x+setup-1)//(hours*60)) for x in range(n))"
    )
    return (
        ("Exact shifts at two and fourteen extra pallets",
         "sum((1+(setup+minutes*x-1)//shift)*(rate+rent*x+"
         "rise*((minutes*x-1+setup)//shift)) for x in range(n))",
         ties, quotes(ties, 1)),
        ("Negated work minutes and a booking credit",
         "sum(credit-((-setup-minutes*x)//shift)*(rate+rent*x) for x in range(n))",
         signed, quotes(signed, 1)),
        ("Squared uplift using hours and minutes",
         cubic, tier, quotes(tier, 2)),
        ("Different pallet times for rent and handling",
         "sum((1+(setup+minutes*x-1)//shift)*rate+rent*x*"
         "(1+(setup+(minutes+1)*x-1)//shift) for x in range(n))",
         dict(n=17, setup=300, minutes=30, shift=360, rate=24500, rent=28), None),
        ("Uplift exponent supplied as a parameter",
         cubic.replace("**2", "**power"), dict(tier, power=2), None),
        ("Rounding to hours before rounding to shifts",
         "sum(rate*((((setup+minutes*x+59)//60)+hours-1)//hours) for x in range(n))",
         dict(n=16, setup=345, minutes=36, hours=6, rate=25000), None),
    )
