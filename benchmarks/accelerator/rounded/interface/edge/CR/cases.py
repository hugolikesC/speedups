"""Sold-out theatre rows with half-up member allocations."""


def cases():
    wide = dict(n=6, front=14, step=2, percent=25, price=2800, discount=700)
    narrow = dict(n=8, front=25, step=-2, percent=30, price=3000, discount=650)
    tier = dict(n=8, front=20, step=3, percent=25, price=4200, fall=10, member=2450)

    def revenue(p):
        total = 0
        for row in range(p["n"]):
            seats = p["front"] + p["step"] * row
            reserved, fraction = divmod(seats * p["percent"], 100)
            if fraction >= 50:
                reserved += 1
            full = p["price"] - p.get("fall", 0) * row * row
            member = p["member"] if "member" in p else full - p["discount"]
            total += full * (seats - reserved) + member * reserved
        return total

    simple = ("sum(price*(front + step*x) - discount*"
              "((percent*(front + step*x) + 50)//100) for x in range(n))")
    # For integer hundredths h, (49-h)//100 is the negative member count.
    signed = ("sum(price*(front + step*x) + discount*"
              "((49 - percent*(front + step*x))//100) for x in range(n))")
    # Full prices fall by row squared. Members always pay a fixed price.
    priced = ("sum((price - fall*x**2)*(front + step*x - "
              "(percent*(front + step*x) + 50)//100) + "
              "member*((50 + front*percent + x*percent*step)//100) for x in range(n))")

    return (
        ("half seat ties", simple, wide, revenue(wide)),
        ("negative member count", signed, narrow, revenue(narrow)),
        ("fixed member price", priced, tier, revenue(tier)),
        ("two rounding offsets", priced.replace("50 + front", "49 + front"), tier.copy(), None),
        ("parameter exponent", priced.replace("**2", "**power"), dict(tier, power=2), None),
        ("nested pair count", simple.replace("//100", "//100//2"), wide.copy(), None),
    )
