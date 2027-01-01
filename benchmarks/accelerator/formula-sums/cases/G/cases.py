"""Six signed pixel totals for downward motion on a discrete display.

A pixel coordinate is rounded toward negative infinity. The moment
sums below use whole plateaus or a correction at a single frame.
"""


def _examples(period, delay, run, length, groups):
    """Use an even period >= 8, delay in 1..period/2 and positive run sizes."""
    # The first frame has offset zero. The next seven frames have
    # offset -1, then seven have -2 and the last has -3. The visible
    # strip grows by one pixel each frame. Its mean widths in the two
    # complete runs are 5 and 12 pixels.
    descent = (
        "caption descent",
        "sum((x + 1) * ((-x)//7) for x in range(n))",
        {"n": 16},
        -7*5 - 2*7*12 - 3*16,
    )

    # Third moment of registered horizontal coordinates in pixels cubed.
    # The lag is one pixel through x=period-2, including exact equality.
    # Sum the cubes from -1 to period-2, then correct the final lag to 2.
    triangle = (period-2)*(period-1)//2
    last = (
        "last pixel drops",
        "sum((x + ((-x - 2)//span))**3 for x in range(n))",
        {"n": period, "span": period},
        triangle*triangle - 1 + (period-3)**3 - (period-2)**3,
    )

    # Compare squared offsets with a one-pixel reference on rows of
    # width x+3. The two outer offsets +1 and -1 contribute nothing.
    # Only rows 1 through half have zero offset, including the last tie.
    half = period//2
    middle = (
        "central error band",
        "sum((x + 3) * (((origin - 2*x)//period) - 1) * "
        "(((origin - 2*x)//period) + 1) for x in range(n))",
        {"n": period-1, "origin": period, "period": period},
        -(half*(half+1)//2 + 3*half),
    )

    # A pan nearly cancels the downward scroll. Each square patch has
    # side x+5. Its signed error in pixel rows is -1 up to delay-1,
    # then zero, since the residual is floor((x-delay)/period).
    top = delay+4
    drift = (
        "nearly matched pan",
        "sum((x + ((-delay - advance*x)//period)) * (x + 5)**2 for x in range(n))",
        {"n": 2*delay+1, "delay": delay, "advance": period-1, "period": period},
        30 - top*(top+1)*(2*top+1)//6,
    )

    # Third moment of a marker's row. The pitch leaves five subpixels
    # per complete run at a stride of 17. Starting on row 2, the counts
    # down through row -4 are 2, run, run, run, run+1, run, 1.
    pitch = 17*run+5
    marker = (
        "one longer plateau",
        "sum(((start - stride*x)//pitch)**3 for x in range(n))",
        {"n": 5*run+4, "start": 2*pitch+17, "stride": 17, "pitch": pitch},
        2*8 - 8*(run+1) - 27*run - 64,
    )

    # Sum squared displacement over strips of x+1 pixels. In group j
    # the displacement is -j and the widths sum to length^2*j plus
    # the triangular number of length. Remove the omitted final strip.
    size = length*groups
    pairs = groups*(groups-1)//2
    squares = pairs*(2*groups-1)//3
    strips = (
        "truncated last strip",
        "sum((x + 1) * ((length - 1 - x)//length)**2 for x in range(n))",
        {"n": size-1, "length": length},
        length*length*pairs*pairs + length*(length+1)//2*squares
        - size*(groups-1)**2,
    )
    return descent, last, middle, drift, marker, strips


def cases():
    return _examples(10**15, 10**12+13, 10**13+37, 10**7+3, 10**8-47)
