"""Measure timing error when downsampling animation keys for playback.

On a 12,000 tick per second clock, each key snaps to the preceding frame
boundary or stays on an exact boundary. A signed playback correction then
shifts the entire frame grid. Sum squared timing errors in ticks squared.
A negative phase places the first captured key before frame zero.
"""

import random as _random


SOURCE = "sum((period*((step*x+phase)//period)+trim-(step*x+phase))**2 for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    step = 12000 // rng.choice((48, 50, 60, 100, 120, 240))
    period = 12000 // rng.choice((20, 24, 25, 30))
    phase = rng.randrange(1 - period, period)
    trim = rng.choice((-1, 1)) * rng.randint(1, 60)  # Up to 5 ms either way.
    return dict(n=n, step=step, period=period, phase=phase, trim=trim)


def typed(params):
    step, phase, period = params["step"], params["phase"], params["period"]
    shift = params["trim"] - phase
    # Expand (shift - step*x + period*y)**2 in the prescribed order.
    # |shift| <= 659, step <= 250 and period <= 600 bound every coefficient.
    c = (shift**2, -2 * step * shift, 2 * period * shift,
         step**2, -2 * step * period, period**2, 0, 0, 0, 0)
    return params["n"], step, phase, period, c


def direct(params):
    step, phase = params["step"], params["phase"]
    period, trim = params["period"], params["trim"]
    total = 0
    for x in range(params["n"]):
        stamp = step * x + phase
        frame = stamp // period
        corrected = frame * period + trim
        total += (corrected - stamp)**2
    return total
