"""Sum squared sample ages in clock ticks squared during rate conversion.

Each output holds the most recent input sample. Output starts a few ticks
before input sample zero, so the first output uses the buffered sample at
index -1. Rounding toward zero would select a sample still in the future.
"""

from random import Random as _Random


SOURCE = (
    "sum((outstep*x + phase - instep*((outstep*x + phase)//instep))**2 "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _Random(seed)
    # Tick counts per output and input sample on a common clock.
    # Convert between 44.1 and 48 kHz or between 32 and 44.1 kHz.
    outstep, instep = rng.choice(((147, 160), (160, 147), (320, 441), (441, 320)))
    phase = -rng.randint(1, 4)
    return {"n": n, "outstep": outstep, "phase": phase, "instep": instep}


def typed(params):
    a, b, d = params["outstep"], params["phase"], params["instep"]
    # Subtract the selected input timestamp d*y from a*x+b before squaring.
    c = (b*b, 2*a*b, -2*b*d, a*a, -2*a*d, d*d, 0, 0, 0, 0)
    return params["n"], a, b, d, c


def direct(params):
    tick = params["phase"]
    step, period = params["outstep"], params["instep"]
    total = 0
    for _ in range(params["n"]):
        # The nonnegative remainder is the age even before tick zero.
        age = tick % period
        total += age * age
        tick += step
    return total
