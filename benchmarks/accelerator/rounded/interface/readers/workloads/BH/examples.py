"""Plan separate quarry deliveries for concentric rings of a circular bed.

The centre disc needs core units of 50 litres at the specified depth.
With equal radial steps, ring x has 2*x+1 times that area. Each ring
has its own delivery slot, with no truck space shared between slots.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    n = rng.randint(8, 30)
    core = 2 * rng.randint(6, 12)
    load = rng.choice((100, 120, 150, 160, 180, 200))
    haul = rng.randint(4500, 12000)
    rate = rng.randint(165, 370)
    tip = rng.randint(65, 130)
    gate = 2 * n

    def job(label, body, **terms):
        params = dict(n=n, core=core, load=load, **terms)
        return label, f"sum({body} for x in range(n))", params

    need = "(core * (2*x + 1))"
    trips = f"(({need} + load - 1) // load)"
    full = f"({need} // load)"
    # Convert the volume and truck capacity to litres for the same quotient.
    litres = "((50*core + 100*core*x) // (50*load))"
    # One tick per half-ring of round-trip travel from the rim, plus
    # tipping time. Each tick lasts two seconds.
    service = "(tip + (gate - (2*x + 1)))"

    return (
        job("Truck visits", trips),
        job("Material and haulage in cents",
            f"rate * {need} + haul * {trips}", rate=rate, haul=haul),
        job("Haulage with unused space fee in cents",
            f"haul * {trips} + fee * (load * {trips} - {need})",
            haul=haul, fee=rng.randint(12, 35)),
        job("Full loads and loose top-up in cents",
            f"bulk * {litres} + loose * ({need} - load * {full})",
            bulk=load * rate + haul, loose=rate + rng.randint(90, 170)),
        # Negating a floor of negative demand rounds up to the next truck.
        job("Sum of squared unused capacities",
            f"( -load * ((-{need})//load) - {need} ) ** 2"),
        # Trucks arrive together. With t trucks, the queue waits through
        # t*(t-1)/2 services, so the factor of two converts ticks to seconds.
        job("Total truck waiting time in seconds",
            f"{service} * ( {trips}**2 - ((load - 1 + core + 2*x*core)//load) )",
            tip=tip, gate=gate),
        # A half-depth sand layer needs its own fleet of partial loads.
        job("Gravel and sand truck visits",
            f"{trips} + ({need} + 2*load - 1) // (2*load)"),
        # Squaring the entire service schedule produces an x**2 * y**2 term.
        job("Sum of squared gate occupancy times",
            f"({service} * {trips})**2", tip=tip, gate=gate),
    )
