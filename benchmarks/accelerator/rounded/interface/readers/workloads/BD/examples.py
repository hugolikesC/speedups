"""Plan independent compressor trials of progressively longer duration."""

from random import Random


def examples(seed):
    rng = Random(seed)
    period = rng.randint(7, 18)
    # Each trial starts with a fresh timer. The first booking fits whole cycles.
    base = dict(n=rng.randint(24, 64), first=period * rng.randint(1, 3),
                step=rng.randint(2, 6), period=period)
    litres = rng.randint(8, 24)
    goal = rng.randint(1, period - 1)
    deviation = "(first + step*x - period*((first + step*x)//period) - goal)"

    return (
        ("Complete cycles within booked minutes",
         "sum((first + step*x)//period for x in range(n))",
         base.copy()),

        ("Whole slots needed to cover every booking",
         "sum((first + step*x + period - 1)//period for x in range(n))",
         base.copy()),

        # Run full cycles and leave the controller on standby for spare minutes.
        ("Motor and standby energy in watt minutes",
         "sum(motor*period*((first + x*step)//period)"
         " + standby*(first + step*x - period*((step*x + first)//period))"
         " for x in range(n))",
         dict(base, motor=rng.randint(650, 1400), standby=rng.randint(8, 35))),

        # The timer reports seconds while the booking sheet uses minutes.
        ("Squared error against target air volume",
         "sum((litres*((60*first + 60*step*x)//(60*period)) - target)"
         " * (litres*((first + step*x)//period) - target) for x in range(n))",
         dict(base, litres=litres, target=litres*rng.randint(5, 14))),

        # Rounding up by negating a floor leaves zero extra time on a tie.
        ("Squared extra minutes to finish the last cycle",
         "sum ( (period * -((-first - step*x) // period)"
         " - (first + step*x)) ** 2 for x in range ( n ) )",
         base.copy()),

        ("Cubed deviation from target idle minutes",
         f"sum({deviation}**3 for x in range(n))",
         dict(base, goal=goal)),

        # A second timer and a fourth power each exceed the model.
        ("Combined cycles for two compressor timers",
         "sum((first + step*x)//period + (first + step*x)//backup"
         " for x in range(n))",
         dict(base, backup=period + rng.randint(1, 5))),

        ("Fourth power of idle time deviation",
         f"sum(({deviation}**2)**2 for x in range(n))",
         dict(base, goal=goal)),
    )
