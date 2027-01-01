"""Signed cubic errors for an optical encoder, in cubic nanometres."""


def cases():
    # Subtract one before flooring to send half-tick ties to the lower tick.
    lower = ("sum((pitch*((start+step*x+half-1)//pitch)-start-step*x)**3 "
             "for x in range(n))")
    forward = dict(n=9, pitch=36, start=-18, step=9, half=18)
    low_total = sum(e**3 for e in (-18, 9, 0, -9, -18, 9, 0, -9, -18))

    # Negate the square of target minus reading, then multiply by that
    # difference. Both numerators give the same rounded tick.
    factored = ("sum(-(start+step*x-pitch*((step*x+start+half)//pitch))**2"
                "*(x*step+start-pitch*((half+start+x*step)//pitch)) for x in range(n))")
    grid = dict(n=7, pitch=24, start=2, step=7, half=12)
    split_total = sum(e**3 for e in (-2, -9, 8, 1, -6, 11, 4))

    # At x = 4 the numerator is -1. The cubic tick coefficient is 100**3.
    reverse = ("sum((pitch*((home-travel*x+half)//pitch)-home+travel*x)**3 "
               "for x in range(n))")
    back = dict(n=9, pitch=100, home=1, travel=13, half=50)
    back_total = sum(e**3 for e in (-1, 12, 25, 38, -49, -36, -23, -10, 3))

    # The altered bias happens to leave the sampled ticks unchanged.
    shifted = factored.replace("half+start", "half+1+start")
    # Only the cubic tick coefficient exceeds the limit.
    excess = reverse.replace("pitch*", "(pitch+1)*")
    # Squared travel indices agree with x on two samples but are not affine.
    curved = lower.replace("step*x+half", "step*x*x+half")
    return (("ties", lower, forward, low_total),
            ("factored", factored, grid, split_total),
            ("reverse", reverse, back, back_total),
            ("shifted", shifted, grid.copy(), None),
            ("excess", excess, back.copy(), None),
            ("curved", curved, dict(forward, n=2), None))
