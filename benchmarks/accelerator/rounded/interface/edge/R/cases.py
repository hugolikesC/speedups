"""Squared pixel distances from a guide across a short raster edge."""


def cases():
    falling = {"n": 8, "start": 1, "step": 3, "scale": 4, "guide": -1}
    rising = {"n": 9, "start": -3, "step": 2, "scale": 5, "guide": 1}
    weighted = {"n": 9, "start": -4003, "step": 3, "scale": 8, "guide": -500}

    # Count the occupied columns by hand, including each left endpoint.
    down = sum((col + 1)**2 for col in (0, -1, -2, -2, -3, -4, -5, -5))
    up = sum((col - 1)**2 for col in (-1, -1, 0, 0, 1, 1, 1, 2, 2))
    # Distances 1,0,0,0,1,1,1,2,2 with weights 1,5,...,33.
    score = 1 + 17 + 21 + 25 + 4 * (29 + 33)

    return (
        ("descending edge",
         "sum((guide - (start - step*x)//scale)**2 for x in range(n))",
         falling, down),
        ("same column twice",
         "sum(((step*x + start)//scale - guide)*((start + x*step)//scale - guide) for x in range(n))",
         rising, up),
        ("weighted scanlines",
         "sum((1 + 4*x)*((start + step*x)//scale - guide)**2 for x in range(n))",
         weighted, score),
        ("different slopes",
         "sum(((step*x + start)//scale - guide)*((start + x*(step + 1))//scale - guide) for x in range(n))",
         rising.copy(), None),
        ("curved numerator",
         "sum((guide - (start - step*x**2)//scale)**2 for x in range(n))",
         falling.copy(), None),
        ("quartic product",
         "sum((1 + x**2)*((start + step*x)//scale - guide)**2 for x in range(n))",
         weighted.copy(), None),
    )
