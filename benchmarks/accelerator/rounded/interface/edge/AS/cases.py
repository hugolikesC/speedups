"""Check square mosaic quotes in cents for openings measured in millimetres."""


def cases():
    # Count the four corners only once, even for a two-tile side.
    frame = (
        "sum((2+x)*(center*((width+step*x)//pitch-2)**2 "
        "+rim*(4*((x*step+width)//pitch)-4)) for x in range(n))"
    )
    p = dict(n=8, width=149, step=17, pitch=50, center=35, rim=62)
    framed = 0
    for x in range(p["n"]):
        side = (p["width"] + p["step"] * x) // p["pitch"]
        edge = 4 * (side - 1)
        interior = side * side - edge
        framed += (2 + x) * (edge * p["rim"] + interior * p["center"])

    # Buy enough tiles to cover the opening, then cut the outer edges.
    cover = (
        "sum((x+1)*(tile*((-width-change*x)//pitch)**2 "
        "-4*trim*((-change*x-width)//pitch)) for x in range(n))"
    )
    q = dict(n=4, width=601, change=-1, pitch=100, tile=57, trim=13)
    covered = 0
    for x in range(q["n"]):
        whole, spare = divmod(q["width"] + x * q["change"], q["pitch"])
        side = whole + (1 if spare else 0)
        covered += (x + 1) * side * (q["tile"] * side + 4 * q["trim"])

    bulk = "sum((x+1)*count*tile*((width+x)//pitch)**2 for x in range(n))"
    r = dict(n=3, count=1000, tile=1000, width=399, pitch=100)
    # The widths 399, 400 and 401 fit three, four and four whole tiles.
    invoice = (9 + 2 * 16 + 3 * 16) * r["count"] * r["tile"]

    # Both growth rates give eight tiles per side in every sampled order.
    slopes = (
        "sum(tile*((width+step*x)//pitch)**2 "
        "+4*trim*((width+(step+1)*x)//pitch) for x in range(n))"
    )
    s = dict(n=5, width=405, step=2, pitch=50, tile=70, trim=10)
    nested = "sum(tile*((width+(step*x)//1)//pitch)**2 for x in range(n))"
    t = dict(n=5, width=405, step=2, pitch=50, tile=70)
    excess = "sum(tile*count*(1+x)*((x+width)//pitch)**2 for x in range(n))"
    u = dict(n=3, count=101, tile=9901, width=399, pitch=100)
    return (
        ("Border tiles with shared corners", frame, p, framed),
        ("Cut tiles across an exact fit", cover, q, covered),
        ("Bulk tile coefficient at the limit", bulk, r, invoice),
        ("Distinct slopes with matching samples", slopes, s, None),
        ("Nested division by one", nested, t, None),
        ("Bulk tile coefficient one over the limit", excess, u, None),
    )
