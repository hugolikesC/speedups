"""Encoder readings from a telescope mount moving at fixed speed.

Each interval advances the gear by fewer ticks than one tooth pitch.
The encoder reports whole teeth and a phase in ticks within the next
tooth. A calibration mark gives the desired phase for exposures.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    pitch = rng.choice((16, 20, 24, 32, 40, 48))
    settings = {
        "n": rng.randint(8, 256),
        "pitch": pitch,
        "advance": rng.randint(pitch // 4, pitch - 1),
        "phase": rng.randrange(pitch),
    }
    mark = rng.randint(1, pitch - 1)

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", {**settings, **extra}

    teeth = "((phase + advance * x) // pitch)"
    ticks = f"(phase + advance * x - pitch * {teeth})"
    # The finer encoder reports half ticks. Its tooth index is unchanged.
    fine = "((2 * (x * advance + phase)) // (2 * pitch))"
    reverse = "((phase - advance*x)//pitch)"
    following = "((phase + advance * (x + 1)) // pitch)"

    return (
        job("Sum of tooth readings", teeth),
        job("Ticks past tooth boundaries", ticks),
        job("Squared tooth readings", f"{teeth} * ((advance * x + phase) // pitch)"),
        job("Tooth and phase cross product", f"{fine} * {ticks}"),
        job("Squared phase error", f"({ticks} - mark)**2", mark=mark),
        # Reverse motion gives signed tooth indices. Cubing the error
        # retains its sign. Every expanded coefficient is at most 6*48**3.
        job("Reverse phase third moment",
            f"((-mark + phase) - (advance*x + pitch*{reverse})) ** 3",
            mark=mark),
        # Consecutive readings have different offsets. The last request
        # uses one line but needs a fourth-degree moment.
        job("Teeth crossed over all intervals", f"{following} - {teeth}"),
        job("Fourth moment of tooth readings", f"{teeth}**2 * {teeth}**2"),
    )
