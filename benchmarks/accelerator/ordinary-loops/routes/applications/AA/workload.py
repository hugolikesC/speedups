"""How many minutes have both a supply and an exhaust ventilation check?

The supply log runs newest first, starting at the end of its last period.
The exhaust log runs forward from a phase within its first period. Each
controller schedules n checks, skipping up to three during startup. The
seed varies both periods in minutes, the exhaust phase and the skipped checks.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Keep scaled timestamps within ten million minutes. For longer
    # histories, the supply start and exhaust stop are both n itself.
    longest = min(10, max(1, 10_000_000 // max(1, n)))
    supply = rng.randint(1, longest)
    exhaust = rng.randint(1, longest)
    phase = rng.randrange(exhaust)
    warmup = min(3, n // 4)
    skip_supply = rng.randint(0, warmup)
    skip_exhaust = rng.randint(0, warmup)
    return (
        n * supply, skip_supply * supply, -supply,
        phase + skip_exhaust * exhaust, n * exhaust, exhaust,
    )


def total(supply_start, supply_stop, supply_step, exhaust_start, exhaust_stop, exhaust_step):
    supply = range(supply_start, supply_stop, supply_step)
    exhaust = range(exhaust_start, exhaust_stop, exhaust_step)
    return sum(minute in exhaust for minute in supply)


def check(supply_start, supply_stop, supply_step, exhaust_start, exhaust_stop, exhaust_step):
    """Merge the two logs from the latest minute back to startup."""
    inlet = supply_start
    last = (exhaust_stop - 1 - exhaust_start) // exhaust_step
    outlet = exhaust_start + last * exhaust_step
    count = 0
    while inlet > supply_stop and outlet >= exhaust_start:
        if inlet > outlet:
            inlet += supply_step
        elif inlet < outlet:
            outlet -= exhaust_step
        else:
            count += 1
            inlet += supply_step
            outlet -= exhaust_step
    return count
