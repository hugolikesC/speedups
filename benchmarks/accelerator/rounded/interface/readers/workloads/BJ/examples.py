"""Frame counts for a caption timing test reel.

Each caption lasts a few centiseconds longer than the previous one.
Only complete frames fit. The same fade length applies at both ends.
"""


def examples(seed):
    from random import Random

    rng = Random(seed)
    fps = rng.choice((24, 25, 30))
    fade = rng.randint(2, 5)
    common = dict(n=rng.randint(16, 128), fps=fps,
                  first_cs=rng.randint(95, 170), step_cs=rng.randint(1, 3))

    def job(label, body, **extra):
        return label, "sum(" + body + " for x in range(n))", dict(common, **extra)

    return (
        job("Visible frames", "fps * (first_cs + step_cs*x) // 100"),
        job("Full opacity frames",
            "((first_cs + step_cs*x)*fps // 100) - 2*fade", fade=fade),

        # The inspection log stores one sample per frame and one change
        # record per adjacent pair within each caption.
        job("Inspection log bytes",
            "sample_bytes * (fps*(first_cs + step_cs*x)//100) + "
            "change_bytes * ((fps*first_cs + fps*step_cs*x)//100 - 1)",
            sample_bytes=rng.choice((8, 16)), change_bytes=rng.choice((4, 8))),

        # Compare every distinct pair in both directions. The caption
        # editor counts centiseconds and the preview player uses milliseconds.
        job("Directed frame comparisons",
            "((10*first_cs + 10*x*step_cs)*fps // 1000) * "
            "(((first_cs + step_cs*x)*fps // 100) - 1)"),

        # Measure full opacity against a two-second target. The cubic score
        # retains the direction of large departures from the target.
        job("Squared hold error",
            "(2*fps - (((first_cs + x*step_cs)*fps // 100) - 2*fade)) ** 2",
            fade=fade),
        job("Cubed hold error",
            "( (fps*(step_cs*x + first_cs)//100) + (-2*fade) - 2*fps )**3",
            fade=fade),

        # A second playback rate needs another rounded line. Squaring the
        # squared error requires degree four even with literal powers of two.
        job("Frame difference between releases",
            "(fps*(first_cs + step_cs*x)//100) - "
            "(other_fps*(first_cs + step_cs*x)//100)",
            other_fps=25 if fps == 24 else 24),
        job("Fourth power hold error",
            "(((fps*(first_cs + step_cs*x)//100) - 2*(fps + fade))**2)**2",
            fade=fade),
    )
