"""Pallet loads for a series of increasingly busy freight departures."""

from random import Random


def examples(seed):
    rng = Random(seed)
    n = rng.randint(8, 96)
    slots = rng.choice((16, 18, 20, 24, 28, 30))
    gain = rng.randint(1, 4)
    # One of the first five trains fills its final wagon exactly.
    base = slots * rng.randint(2, 4) - gain * rng.randrange(5)
    load = dict(n=n, base=base, gain=gain, slots=slots)
    plan = (base + gain * (n // 2) + slots - 1) // slots
    return (
        ("Wagons needed",
         "sum((base + gain*x + slots - 1)//slots for x in range(n))",
         load.copy()),
        ("Unused pallet positions",
         "sum(slots*((base+gain*x+slots-1)//slots)-base-gain*x for x in range(n))",
         load.copy()),
        # Wagons use one ramp for 2*half minutes each. The first starts at once.
        ("Wagon minutes waiting for the ramp",
         "sum(half*((base+gain*x+slots-1)//slots)*"
         "(((x*gain+base-1+slots)//slots)-1) for x in range(n))",
         dict(load, half=rng.randint(3, 9))),
        # Each unfilled pallet position needs a block to secure the cargo.
        ("Hire and blocking costs in cents",
         "sum(hire*((base+gain*x+slots-1)//slots) + block*"
         "(slots*((2*(base+x*gain+slots-1))//(2*slots))-(base+gain*x)) "
         "for x in range(n))",
         dict(load, hire=rng.randint(18000, 35000), block=rng.randint(45, 120))),
        # Flooring the negative load gives the negative of the wagon count.
        ("Squared deviation from the planned wagon count",
         "sum( (plan + ((-base - gain*x) // slots)) ** 2 for x in range(n))",
         dict(load, plan=plan)),
        ("Gross tonne kilometres including wagon tare",
         "sum(km * ((base + gain*x)*tonnes - tare*((-(gain*x + base)) // slots)) "
         "for x in range(n))",
         dict(load, km=rng.randint(60, 360), tonnes=rng.randint(1, 2),
              tare=rng.randint(18, 25))),
        ("Wagons for separate dry and chilled loads",
         "sum((base+gain*x+slots-1)//slots + (cold+gain*x+reefer-1)//reefer "
         "for x in range(n))",
         dict(load, cold=rng.randint(6, 20), reefer=slots-4)),
        ("Wagons with accelerating pallet growth",
         "sum((base+gain*x*x+slots-1)//slots for x in range(n))",
         dict(load, n=min(n, 12))),
    )
