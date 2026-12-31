"""Cumulative water readings and usage outside a fixed cooling load."""

from random import Random


NAMES = (
    "opening", "meter", "cooling", "other", "cooling_draw",
    "pulses", "following", "third",
)

SOURCE = (
    "opening, meter = meter, meter + pulses\n"
    "cooling += cooling_draw\n"
    "other += 10 * (meter - opening) - cooling_draw\n"
    "pulses, following, third = following, third, pulses"
)


def generate(seed):
    rng = Random(seed)
    pulses = rng.randint(450, 900)
    following = rng.randint(300, 700)
    third = rng.randint(100, 350)
    cooling_draw = rng.randint(350, 950)
    days = rng.randint(0, 10)
    used = days * (pulses + following + third)
    meter = rng.randint(50_000, 900_000) + used
    cooling = days * 3 * cooling_draw
    other = 10 * used - cooling
    return (meter - third, meter, cooling, other, cooling_draw,
            pulses, following, third)


def direct(state, ticks):
    opening, meter, cooling, other, cooling_draw, pulses, following, third = state
    for _ in range(ticks):
        opening, meter = meter, meter + pulses
        cooling += cooling_draw
        other += 10 * (meter - opening) - cooling_draw
        pulses, following, third = following, third, pulses
    return (opening, meter, cooling, other, cooling_draw,
            pulses, following, third)
