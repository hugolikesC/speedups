"""Two exact totals for quadratic profiles crossing straight boundaries."""


def cases():
    # Count raster samples between a straight baseline and a parabolic roof.
    # Both boundaries count. The column at a contains one sample, while
    # the other crossing at b/2 falls halfway between columns.
    a, b = 12345, 370001
    gap = ("*", ("-", "x", a), ("-", b, ("*", 2, "x")))
    samples = ("if", ">=", -2, b + 2*a, -a*b, ("+", gap, 1), 0)

    # Compute the second time moment of a shutter about the run midpoint.
    # A parabolic blade crosses a straight slit. Open ticks have weight
    # two, exact contact has weight one and closed ticks have weight zero.
    n = 10**15
    k, scale = 10**6, 10**9
    p = scale * (n - 2) + 1
    # (x - k)(scale*x - p) vanishes at k and n - 2 + 1/scale.
    curve = (scale, -p - scale*k, p*k)
    weight = ("if", "==", *curve, 1, ("if", "<", *curve, 2, 0))
    midpoint = ("*", 500000, ("*", 100000, 10000))
    offset = ("-", "x", midpoint)
    moment = ("*", ("*", offset, offset), weight)
    return (("raster", 200000, samples), ("shutter", n, moment))
