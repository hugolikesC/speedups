"""Signed force commands from two actuators on a vibration fixture."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid pulse count or time base")
    if n == 0:
        return horizon, ()

    value = (seed + 123456789) & 0xFFFFFFFF

    def draw(limit):
        nonlocal value
        value = (22695477 * value + 1) & 0xFFFFFFFF
        return value * limit >> 32

    # Dwell at successively shorter half-periods and then return to longer ones.
    durations = (160, 128, 100, 80, 64, 48, 40, 32, 24, 20, 16)
    sweep = durations + durations[-2:0:-1]
    setting = draw(len(sweep))
    pulses = []
    clock = 0
    while len(pulses) < n:
        half = sweep[setting]
        setting = (setting + 1) % len(sweep)
        clock += (2 + draw(5)) * half
        cycles = 4 + draw(9)
        width = half if draw(2) else 3 * half // 4
        step = 100 * (10 + draw(91))
        lag = draw(3) * (half // 4)
        gain = (-4, -2, -1, 0, 0, 1, 2, 4)[draw(8)]

        for i in range(cycles):
            # Each actuator reverses direction after half a cycle. Taper the
            # force near the beginning and end of each constant-frequency run.
            force = step * min(3, i + 1, cycles - i)
            at = clock
            pulses.append((at, at + width, force))
            pulses.append((at + half, at + half + width, -force))
            if gain:
                delayed = at + lag
                second = force * gain // 4
                pulses.append((delayed, delayed + width, second))
                pulses.append((delayed + half, delayed + half + width, -second))
            clock += 2 * half
            if len(pulses) >= n:
                break

    # A shortened export may stop partway through the last pair. Preserve
    # common boundaries when mapping nominal times to the requested clock.
    del pulses[n:]
    span = clock + 2 * half
    rounding = span // 2
    events = tuple(
        ((a * horizon + rounding) // span, (b * horizon + rounding) // span, force)
        for a, b, force in pulses
    )
    return horizon, events


def direct(horizon, events):
    """Reference for small recording clocks."""
    differences = [0] * (horizon + 1)
    for start, stop, force in events:
        differences[start] += force
        differences[stop] -= force
    differences.pop()
    return tuple(sorted(Counter(accumulate(differences)).items()))
