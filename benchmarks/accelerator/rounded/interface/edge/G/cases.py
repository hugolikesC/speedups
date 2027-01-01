"""Timing errors for animation keys snapped to a playback frame grid."""


def cases():
    # The later frame wins a half-frame tie. A seven-tick trim makes the
    # choice observable even after squaring. The first key is at -200.
    ties = ("sum((period*((step*x+phase+half)//period)+trim-step*x-phase)**2 "
            "for x in range(n))")
    near = dict(n=9, period=400, step=100, phase=-200, half=200, trim=7)
    tie_cost = sum(e*e for e in (207, 107, 7, -93, 207, 107, 7, -93, 207))

    # Both factors use the same frame. The second numerator cancels an x.
    product = ("sum((phase+x*step-period*((x*step+phase)//period))*"
               "(step*x+phase-period*((phase+(step+1)*x-x)//period)) "
               "for x in range(n))")
    grid = dict(n=7, step=200, phase=50, period=500)
    cost = sum(r*r for r in (50, 250, 450, 150, 350, 50, 250))

    # In reverse, the second key at -1 falls on frame -1. Later keys
    # receive greater weight and every snapped frame shifts one tick early.
    reverse = ("sum((x+1)*(period*((start-x*gap)//period)-lag-start+x*gap)**2 "
               "for x in range(n))")
    back = dict(n=6, period=480, start=199, gap=200, lag=1)
    weighted = sum(i*e*e for i, e in enumerate((-200, -480, -280, -80, -360, -160), 1))

    # Removing the cancellation changes the slope even though these seven
    # keys happen to retain their frame numbers.
    slopes = product.replace("(step+1)*x-x", "(step+1)*x")
    curved = "sum((period*((phase+step*x+x*(x-1))//period)-step*x-phase)**2 for x in range(n))"
    exponent = "sum((period*((phase+step*x)//period)-step*x-phase)**power for x in range(n))"
    return (("ties", ties, near, tie_cost),
            ("regrouping", product, grid, cost),
            ("reverse", reverse, back, weighted),
            ("slopes", slopes, grid.copy(), None),
            ("acceleration", curved, grid.copy(), None),
            ("exponent", exponent, dict(grid, power=2), None))
