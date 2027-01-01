"""Refill water dispensers along a row of increasingly busy market stalls."""

from random import Random


def examples(seed):
    rng = Random(seed)
    # Demand and jug capacity are in whole litres. Each dispenser needs
    # at least one jug. The pump fills a jug in two minutes.
    shared = {
        "n": rng.randint(8, 32),
        "litres": rng.randint(12, 45),
        "gain": rng.randint(1, 4),
        "jug": rng.choice((12, 15, 18, 20)),
    }
    swap = rng.randint(8, 25)
    target = 60 * rng.randint(6, 13)
    demand = "(litres + gain*x)"
    jugs = "((litres + gain*x + jug - 1)//jug)"
    # Convert the same whole-litre threshold and divisor to millilitres.
    scaled = "((1000 * (jug - 1 + litres + x*gain)) // (1000 * jug))"

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", {**shared, **extra}

    return (
        job("Jugs to fill", jugs),
        job("Litres delivered", f"jug * {jugs}"),
        # After the first jug each replacement adds a swap to the fill time.
        job("Service seconds", f"120*{jugs} + swap*({jugs} - 1)", swap=swap),
        # Jugs within one batch wait 0, 2, 4, ... minutes to start filling.
        job("Pump queue minutes", f"{scaled} * ({jugs} - 1)"),
        # Negating the floor of negative demand rounds up to whole jugs.
        job("Squared spare litres", f"(-{demand} - jug * ((-{demand}) // jug)) ** 2"),
        job(
            "Jug-weighted schedule error",
            f"{jugs} * ((target + swap) - (120 + swap)*{jugs})**2",
            target=target,
            swap=swap,
        ),
        # Quarter-litre servings require a second independent package size.
        job(
            "Jugs and cup sleeves",
            f"{jugs} + (4*{demand} + sleeve - 1)//sleeve",
            sleeve=rng.choice((100, 120, 200)),
        ),
        # Rounding each dispenser's jug count to cart trips nests the floors.
        job("Loaded cart trips", f"({jugs} + cart - 1)//cart", cart=rng.randint(2, 5)),
    )
