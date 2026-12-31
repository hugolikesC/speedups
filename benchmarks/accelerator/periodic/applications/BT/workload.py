"""Discrete energy meter for two LED banks playing periodic fades."""

from itertools import cycle, islice


def _bank(preset, period, floor, falling):
    # Decode the leg length, ramp strength, phase and low power setting.
    preset, extra = divmod(preset, period - 3)
    preset, gain = divmod(preset, 5)
    preset, phase = divmod(preset, period)
    preset, trim = divmod(preset, 21)
    first = 2 + extra
    last = period - first
    unit = -(1 + gain) if falling else 2 + gain

    # The two legs travel the same number of watts in opposite directions.
    rates = (unit * last,) * first + (-unit * first,) * last
    watts = floor + trim
    if falling:
        watts -= unit * first * last
    watts += sum(rates[:phase])
    rates = rates[phase:] + rates[:phase]
    changes = tuple(rate - rates[i - 1] for i, rate in enumerate(rates))
    return preset, watts, rates[-1], changes


def generate(seed, ticks):
    # A fixed catalogue stride varies both banks for consecutive preset IDs.
    preset, extra = divmod(seed * 1000003, 6)
    period = 5 + extra
    preset, warm, warm_rate, warm_changes = _bank(preset, period, 40, False)
    _, cool, cool_rate, cool_changes = _bank(preset, period, 20, True)
    state = (warm, warm_rate, cool, cool_rate, 0)
    schedule = tuple(
        (
            (1, 1, 0, 0, 0, dw),
            (0, 1, 0, 0, 0, dw),
            (0, 0, 1, 1, 0, dc),
            (0, 0, 0, 1, 0, dc),
            (250, 250, 250, 250, 1, 250 * (dw + dc)),
        )
        for dw, dc in zip(warm_changes, cool_changes)
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    warm, warm_rate, cool, cool_rate, energy = state
    changes = ((step[1][-1], step[3][-1]) for step in schedule)
    for dw, dc in islice(cycle(changes), ticks):
        warm_rate += dw
        cool_rate += dc
        warm += warm_rate
        cool += cool_rate
        energy += 250 * (warm + cool)
    return warm, warm_rate, cool, cool_rate, energy
