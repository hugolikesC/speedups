"""Six exact rate totals. Tick numbers x start at zero."""


def _launch(n):
    # A race awards cubic points above the reference pace and charges
    # a fixed entry fee otherwise. The excess is x². Only the opening
    # tick ties, so replace its single point in the sum of cubes.
    source = ("sum((x + 1)**3 if x * (x + pace) > pace * x else -fee "
              "for x in range(n))")
    params = {"n": n, "pace": 10**15, "fee": 37}
    want = (n*(n+1)//2)**2 - 1 - params["fee"]
    return "Opening tie incurs the entry fee", source, params, want


def _peak(last):
    # A voxel preview counts a cube of side 2x+1 when its signal meets
    # the reference. Subtracting the right signal from the left gives
    # -(x-last)². The repeated root is the last included tick.
    source = ("sum((2 * x + 1)**3 for x in range(n) if "
              "gain * x**2 + drift * x >= (gain + 1) * x**2 + peak)")
    params = {"n": last+1, "gain": 10**15-1, "drift": 2*last, "peak": last*last}
    return "Final tick reaches the reference", source, params, (2*last+1)**3


def _layers(n, skip):
    # A growing cube adds one shell of unit cells per tick. Its load
    # is below the cap by (x-skip)². The strict test omits the touching
    # shell. The complete shell sum telescopes to n³.
    source = ("sum((x + 1)**3 - x**3 for x in range(n) "
              "if x * (span - x) < cap)")
    params = {"n": n, "span": 2*skip, "cap": skip*skip}
    want = n**3 - (3*skip*(skip+1) + 1)
    return "One missing shell at peak load", source, params, want


def _adjacent(k):
    # The bonus in points is available only strictly between two roots.
    # The excess factors as (x-k)*(k+1-x), leaving no integer winner.
    # All ticks instead deduct consecutive odd numbers, totaling -n².
    n = 2*k+2
    source = ("sum((x + 1)**3 if x * (duration - x) > target "
              "else -(2 * x + 1) for x in range(n))")
    params = {"n": n, "duration": 2*k+1, "target": k*(k+1)}
    return "Bonus window between adjacent ticks", source, params, -n*n


def _offset(n, pitch):
    # A scanner advances pitch subpixels per tick. A perfect alignment
    # would trigger a square sample patch instead of an odd-length scan.
    # The double root 1+1/pitch is fractional. Rounding it to tick one
    # would count four samples there instead of three.
    source = ("sum((x + 1)**2 if (pitch * x - mark)**2 == 0 "
              "else 2 * x + 1 for x in range(n))")
    params = {"n": n, "pitch": pitch, "mark": pitch+1}
    return "Alignment one subpixel past a tick", source, params, n*n


def _crossing(n):
    # A rectangular preview of (x+1) by (x+2) pixels fits while its
    # overrun stays below one. At every tick through stop the overrun
    # is nonpositive. At stop+1 it is stop+1. The positive real root
    # exceeds stop by less than 1/stop, invisible at large float scales.
    # Sum i*(i+1) for i=1..m by telescoping consecutive triple products.
    source = ("sum((x + 1) * (x + 2) for x in range(n) "
              "if x * (x - stop) < 1)")
    params = {"n": n, "stop": n-2}
    m = n-1
    return "Strict crossing just after a tick", source, params, m*(m+1)*(m+2)//3


def cases():
    return (_launch(10**15),
            _peak(31_622_776),
            _layers(10**12 + 51, 15_000_001),
            _adjacent(31_622_776),
            _offset(10**14 + 3, 22_360_679),
            _crossing(10**15))
