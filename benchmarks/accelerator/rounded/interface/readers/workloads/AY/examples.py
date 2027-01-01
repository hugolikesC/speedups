"""Moments for a helical inspection scan of a cylinder on a turntable.

The encoder reports 48 to 80 pulses per turn. The camera takes an exposure
every 2 to 8 pulses. The screw pitch gives the lift in motor steps per turn.
The carriage takes the whole step at or below the ideal height, even on a
reverse sweep. Multiplying the remaining fraction of a step by the pulse
count per turn gives integer lag. The datum is a calibrated height near the
first exposure.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    # The constant term in the squared lag is at most (12 * 79)**2.
    ticks = rng.choice((48, 60, 72, 80))
    phase = rng.randrange(ticks)
    pitch = rng.randint(6, 12)
    setup = dict(n=rng.randint(8, 256), step=rng.randint(2, 8),
                 ticks=ticks, phase=phase, pitch=pitch)
    datum = pitch * phase // ticks + rng.randint(-2, 2)
    return (
        (
            "Forward lift total",
            "sum(pitch*(phase + step*x)//ticks for x in range(n))",
            setup.copy(),
        ),
        (
            "Frame and lift cross moment",
            "sum(x * (pitch*(phase + step*x)//ticks) for x in range(n))",
            setup.copy(),
        ),
        (
            "Squared lift distance from the datum",
            "sum((pitch*(phase + step*x)//ticks - datum) * "
            "(pitch*(phase + step*x)//ticks - datum) for x in range(n))",
            dict(setup, datum=datum),
        ),
        (
            # The lift channel counts both encoder edges. The lag channel
            # counts pulses, so its numerator and divisor are both halved.
            "Lift and lag cross moment",
            "sum((2*pitch*(phase + step*x)//(2*ticks)) * "
            "(pitch*(phase + step*x) - ticks*((phase + step*x)*pitch//ticks)) "
            "for x in range(n))",
            setup.copy(),
        ),
        (
            "Reverse sweep squared lag",
            "sum((pitch*(phase - step*x) - ticks * "
            "((-pitch * (step*x - phase)) // ticks)) ** 2 for x in range(n))",
            setup.copy(),
        ),
        (
            "Reverse sweep third moment about the datum",
            "sum( - (datum - ((phase - step*x) * pitch // ticks))**3 "
            "for x in range(n))",
            dict(setup, datum=datum),
        ),
        (
            # Comparing two distinct screw pitches requires two rounded lines.
            "Squared separation of two pitch settings",
            "sum((pitch*(phase + step*x)//ticks - "
            "other*(phase + step*x)//ticks)**2 for x in range(n))",
            dict(setup, other=pitch + 1),
        ),
        (
            # The fourth moment exceeds the supported degree.
            "Reverse sweep fourth moment about the datum",
            "sum((((phase - step*x)*pitch//ticks - datum)**2)**2 "
            "for x in range(n))",
            dict(setup, datum=datum),
        ),
    )
