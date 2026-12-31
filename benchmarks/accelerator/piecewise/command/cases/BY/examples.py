"""Two exact totals on fine measurement grids."""


def cases():
    # Coating volume in cubic micrometres on a 200 mm panel.
    # Each strip is one micrometre long. The panel widens, then narrows.
    width = ("if", "<", 0, 2, -199999, ("+", 80000, "x"), ("-", 280000, "x"))
    # Primer mask edges are at 60001/3 and 450002/3 micrometres.
    p, q = 60001, 450002
    primer = ("if", "<", 9, -3*(p+q), p*q, 14, 0)
    # Varnish starts past 450002/5 and stops strictly before 160000.
    varnish = ("if", ">", -5, q+5*160000, -q*160000, 6, 0)
    panel = ("*", width, ("+", primer, varnish))

    # Second time moment of optical power about half a second, in mW fs^3.
    # One sample per femtosecond. A short flash sits above a 4 mW background.
    offset = ("-", "x", ("*", 500000, ("*", 1000000, 1000)))
    center = 775000000000000
    flash = ("if", "<", 1, -2*center, center*center-2, 65, 4)
    # The first pulse remains positive by one unit at its last tick b.
    a, b = 125000000000000, 550000000000000
    power = ("if", ">", -1, a+b, 1-a*b, 800, flash)
    # Opening half a tick before b admits just the last tick of that pulse.
    edge, stop = 2*b-1, 900000000000000
    moment = ("*", power, ("*", offset, offset))
    gate = ("if", "<", 2, -edge-2*stop, edge*stop, moment, 0)
    return (("panel", 200000, panel), ("shutter", 10**15, gate))
