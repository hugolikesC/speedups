"""Sample a film projector's shutter pulses against a common clock.

Frame x is due at (rate*x + phase)/fps sample ticks relative to sync.
A negative phase lets the first trigger precede sync. The fixed cadence
uses the nearest whole number of ticks per frame, rounding ties up.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    fps = rng.choice((18, 24, 25, 30))
    rate = rng.choice((250, 256, 500))
    timing = dict(n=rng.randint(8, 256), rate=rate, fps=fps,
                  phase=rng.randrange(1 - fps, fps))
    stride = (rate + fps // 2) // fps
    width = rng.randint(1, rate // (2 * fps))

    def job(label, body, **extra):
        return label, f"sum({body} for x in range(n))", {**timing, **extra}

    return (
        job("Sum of shutter opening ticks", "(rate*x + phase)//fps"),
        job("Drift from fixed cadence",
            "(rate*x + phase)//fps - stride*x", stride=stride),

        # A pulse from y to y+width contributes the difference of the
        # squared endpoints to twice the first moment of exposure time.
        job("Twice the first exposure moment",
            "(((rate*x + phase)//fps) + width)**2"
            " - ((rate*x + phase)//fps)**2", width=width),
        job("Squared cadence drift",
            "((rate*x + phase)//fps - stride*x)"
            " * ((2*phase + 2*rate*x)//(2*fps) - stride*x)", stride=stride),

        # Latching on the first sample at or after the target needs a ceiling.
        job("Cubic drift for late latching",
            "(-((-rate*x - phase) // fps) - x*stride)**3", stride=stride),
        # Measure the early opening error in units of one tick divided by fps.
        job("Squared early opening error",
            "(rate * x + phase - fps * ((phase + x * rate) // fps)) ** 2"),

        # A second rounded origin and a fourth power exceed the interface.
        job("Total ticks across adjacent frame intervals",
            "(rate*(x+1) + phase)//fps - (rate*x + phase)//fps"),
        job("Fourth moment of cadence drift",
            "(((rate*x + phase)//fps - x*stride)**2)**2", stride=stride),
    )
