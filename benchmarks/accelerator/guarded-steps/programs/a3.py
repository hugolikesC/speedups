"""How much energy does a thermostatic oven use and how hot does its workpiece get?"""


def initial(seed):
    part = 8500 + seed % 6501
    return 19500 + seed % 3001, part, 290 + seed % 151, 1, 0, part


def step(wall, part, power, heater, energy, peak):
    if wall >= 23000:
        heater = 0
    elif wall <= 21800:
        heater = 1
    heat = power * heater
    transfer = (wall - part) // 11
    wall += heat - transfer - (wall - 2000) // 173
    part += transfer
    energy += heat
    if part > peak:
        peak = part
    return wall, part, power, heater, energy, peak


def control(state, ticks):
    wall, part, power, heater, energy, peak = state
    switches = {} if ticks > 256 else None
    while ticks:
        if wall >= 23000:
            if heater and switches is not None:
                # A repeated switch-off has the same future temperatures.
                # The first pass already contributed its maximum to peak.
                key = (wall, part)
                prior = switches.get(key)
                if prior is None:
                    switches[key] = (ticks, energy)
                else:
                    remaining, old_energy = prior
                    cycles, ticks = divmod(ticks, remaining - ticks)
                    energy += cycles * (energy - old_energy)
                    switches = None
                    if not ticks:
                        break
            heater = 0
        elif wall <= 21800:
            heater = 1
        heat = power * heater
        transfer = (wall - part) // 11
        wall += heat - transfer - (wall - 2000) // 173
        part += transfer
        energy += heat
        if part > peak:
            peak = part
        ticks -= 1
    return wall, part, power, heater, energy, peak
