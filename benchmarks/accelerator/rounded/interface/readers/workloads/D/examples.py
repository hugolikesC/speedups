"""A production line assigns each batch the first slot at or after release.

An exact boundary can start immediately. Releases are at least one slot apart,
so two batches never compete for the same start. The original plan booked
consecutive slots starting at zero. All times are in whole minutes.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    slot = rng.choice((10, 12, 15))
    plan = dict(n=rng.randint(8, 256), slot=slot, first=rng.randrange(slot),
                gap=rng.randint(slot+1, 2*slot-1))
    prices = dict(plan, holding=rng.randint(2, 8), shift=rng.randint(15, 70))
    sizes = dict(plan, units=rng.randint(3, 10), growth=rng.randint(1, 3))

    booked = "((first + gap*x + slot - 1)//slot)"
    wait = f"(slot*{booked} - (first + gap*x))"
    # The calendar records seconds after rounding the release up in minutes.
    seconds = "((60*(first + gap*x + slot - 1))//(60*slot))"
    cost = f"holding*{wait} + shift*({seconds} - x)"
    squared = f"{wait} * (slot*((x*gap + slot + first - 1)//slot) - first - x*gap)"

    # Two other ways to round up, including a release at minute zero.
    signed = "(-slot*((-first - gap*x)//slot) - (first + gap*x))"
    weighted = f"(units + growth*x) * {signed}**2"
    cubic = "(slot * (1 + ((first + x*gap - 1) // slot)) - (first + gap*x)) ** 3"

    # A slower cadence needs a different rounded slope. Weighting the cubic
    # penalty by the growing batch size requires degree four.
    slower = "((first + (gap+1)*x + slot - 1)//slot)"
    return (
        ("Slots behind plan", f"sum({booked} - x for x in range(n))", plan.copy()),
        ("Minutes waiting", f"sum({wait} for x in range(n))", plan.copy()),
        ("Holding and shift charges", f"sum({cost} for x in range(n))", prices),
        ("Squared waits", f"sum({squared} for x in range(n))", plan.copy()),
        ("Unit-weighted squared waits", f"sum({weighted} for x in range(n))", sizes.copy()),
        ("Cubic delay penalty", f"sum( {cubic} for x in range(n) )", plan.copy()),
        ("One minute slower", f"sum({slower} - {booked} for x in range(n))", plan.copy()),
        ("Cubic penalty by batch size", f"sum((units+growth*x)*{cubic} for x in range(n))", sizes),
    )
