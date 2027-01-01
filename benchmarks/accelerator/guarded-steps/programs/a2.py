"""How much charge does a photodiode collect behind a rotating shutter?"""


def initial(seed):
    period = 17 + seed % 83
    opening = 4 + (seed // 13) % (period - 5)
    return seed % period, period, opening, 3 + seed % 23, 0, 0


def step(phase, period, opening, flux, charge, turns):
    if phase < opening:
        charge += flux
    phase += 1
    if phase == period:
        phase = 0
        turns += 1
    return phase, period, opening, flux, charge, turns


def control(state, ticks):
    phase, period, opening, flux, charge, turns = state
    laps, end = divmod(phase + ticks, period)
    lit = laps * opening + min(end, opening) - min(phase, opening)
    return end, period, opening, flux, charge + lit * flux, turns + laps
