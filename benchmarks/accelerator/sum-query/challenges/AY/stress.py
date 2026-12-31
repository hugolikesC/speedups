"""Eight integer sums with singleton tables and strictly negative fields."""


def cases():
    offsets = ((-1, -1, -1, -1),)
    source = "sum(a[0] for a in offsets)"
    expected = sum(a[0] for a in offsets)
    yield "single", source, {"offsets": offsets}, expected

    pivots = ((-1, -10, -7, -2),)
    readings = (
        (-1, -3, -4, -9),
        (-1, -3, -4, -9),
        (-2, -1, -5, -8),
        (-1, -12, -2, -2),
    )
    source = "sum((a[1] - b[1]) * b[2] + a[3] for a in pivots for b in readings if b[0] == a[0])"
    expected = sum(
        (a[1] - b[1]) * b[2] + a[3]
        for a in pivots
        for b in readings if b[0] == a[0]
    )
    yield "duplicates", source, {"pivots": pivots, "readings": readings}, expected

    samples = ((-1, -6, -7, -3), (-999999, -9, -5, -7), (-1000000, -1, -3, -6))
    thresholds = ((-999999, -4, -1, -1),)
    source = "sum((s[1] - t[1]) * s[2] for s in samples for t in thresholds if s[0] < t[0])"
    expected = sum(
        (s[1] - t[1]) * s[2]
        for s in samples
        for t in thresholds if s[0] < t[0]
    )
    yield "strict", source, {"samples": samples, "thresholds": thresholds}, expected

    levels = ((-5, -2, -7, -1), (-6, -7, -8, -9), (-1, -4, -8, -2))
    floors = ((-5, -3, -4, -6),)
    marks = ((-5, -6, -3, -7), (-1, -1, -1, -8), (-6, -2, -7, -9))
    source = "sum(x[1] * (y[1] - z[1]) for x in levels for y in floors if y[0] <= x[0] for z in marks if z[0] >= y[0])"
    expected = sum(
        x[1] * (y[1] - z[1])
        for x in levels
        for y in floors if y[0] <= x[0]
        for z in marks if z[0] >= y[0]
    )
    yield "inclusive", source, {"levels": levels, "floors": floors, "marks": marks}, expected

    anchors = ((-1, -9, -3, -4),)
    options = ((-3, -4, -1, -5), (-2, -8, -3, -3), (-2, -8, -3, -3))
    copies = ((-8, -6, -5, -7), (-8, -6, -5, -7))
    source = "sum(-7 for a in anchors for b in options if a[0] != b[2] for c in copies)"
    expected = sum(
        -7
        for a in anchors
        for b in options if a[0] != b[2]
        for c in copies
    )
    yield "constant", source, {"anchors": anchors, "options": options, "copies": copies}, expected

    starts = ((-5, -1, -4, -3),)
    ends = ((-5, -5, -2, -8), (-6, -3, -2, -7))
    tags = ((-7, -1, -6, -3),)
    source = "sum((a[2] - b[3]) * c[1] for a in starts for b in ends if b[0] > a[0] for c in tags if c[1] == a[1])"
    expected = sum(
        (a[2] - b[3]) * c[1]
        for a in starts
        for b in ends if b[0] > a[0]
        for c in tags if c[1] == a[1]
    )
    yield "nomatch", source, {"starts": starts, "ends": ends, "tags": tags}, expected

    rates = ((-1000000, -999999, -999998, -999999),)
    scales = ((-999999, -1000000, -999999, -1000000),)
    shifts = ((-999998, -1000000, -999999, -1000000),)
    source = "sum((x[0] - x[1]) * (x[2] - x[3]) * (y[0] - y[1]) * (y[2] - y[3]) * (z[0] - z[1]) * (z[2] - z[3]) for x in rates for y in scales if y[0] > x[0] for z in shifts if x[3] == z[2])"
    expected = sum(
        (x[0] - x[1]) * (x[2] - x[3]) * (y[0] - y[1])
        * (y[2] - y[3]) * (z[0] - z[1]) * (z[2] - z[3])
        for x in rates
        for y in scales if y[0] > x[0]
        for z in shifts if x[3] == z[2]
    )
    yield "cancel", source, {"rates": rates, "scales": scales, "shifts": shifts}, expected

    stagea = ((-8, -1000000, -7, -6),)
    stageb = ((-7, -1000000, -6, -5),)
    stagec = ((-6, -1000000, -5, -4),)
    staged = ((-5, -1000000, -4, -3),)
    stagee = ((-4, -1000000, -3, -2),)
    stagef = ((-3, -1000000, -2, -1),)
    stageg = ((-2, -1000000, -1, -1),)
    stageh = ((-1, -1000000, -1, -1),)
    source = "sum(a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1] for a in stagea for b in stageb if b[0] == a[2] for c in stagec if c[0] == b[2] for d in staged if d[0] == c[2] for e in stagee if e[0] == d[2] for f in stagef if f[0] == e[2] for g in stageg if g[0] == f[2] for h in stageh if h[0] == g[2])"
    expected = sum(
        a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1]
        for a in stagea
        for b in stageb if b[0] == a[2]
        for c in stagec if c[0] == b[2]
        for d in staged if d[0] == c[2]
        for e in stagee if e[0] == d[2]
        for f in stagef if f[0] == e[2]
        for g in stageg if g[0] == f[2]
        for h in stageh if h[0] == g[2]
    )
    data = {
        "stagea": stagea, "stageb": stageb, "stagec": stagec, "staged": staged,
        "stagee": stagee, "stagef": stagef, "stageg": stageg, "stageh": stageh,
    }
    yield "wide", source, data, expected
