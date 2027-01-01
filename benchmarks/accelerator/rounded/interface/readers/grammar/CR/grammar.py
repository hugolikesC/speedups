"""Signed affine coefficients on both sides of the rounded-line limit."""


def examples():
    limit = 10**15
    rows = []

    def add(body, n=19, **params):
        rows.append((f"sum({body} for x in range(n))", dict(n=n, **params)))

    # A cube lands exactly on the limit. Move either coefficient by one
    # before applying the sign, leaving the other coefficient small.
    for sign in ("", "-"):
        for delta in (" - 1", "", " + 1"):
            add(f"({sign}(rate**3{delta})*x - 17)//31", rate=100000)
            add(f"(23*x + {sign}(rate**3{delta}))//37", rate=100000)

    # The squares cancel to leave a slope of 4*step.
    add("((x+step)**2 - (x-step)**2 - span)//19", step=limit//4, span=limit)
    add("((x+step)**2 - (x-step)**2 + x - span)//19", step=limit//4, span=limit)

    # Remove the quadratic term and shift the intercept to the lower bound.
    side = 31622777
    trim = side**2 - limit
    add("((x-side)*(x+side) - x*x + trim + 2*x)//17", side=side, trim=trim)
    add("((x-side)*(x+side) - x*x + trim - 1 + 2*x)//17", side=side, trim=trim)

    # Large terms can disappear before division, subject to the intermediate cap.
    add("(span**3*span*x - span**3*span*x + span*(x-1))//7", span=limit)
    add("((span**3*span+1 - span**3*span-1)*x + span*(x-1))//7", span=limit)

    # Check each occurrence before deciding if two lines have the same ratio.
    add("(span*(x-1))//10 + (half*x-half)//5", span=limit, half=limit//2)
    add("(span*x-1)//3 + (2*(span*x-1))//6", span=limit)
    add("((span*x+x)//5)**0", n=0, span=limit)
    add("(span*(x-1) + x*x)//19", span=limit)

    add("(start + step*x + size-1)//size", start=7, step=3, size=16)
    add("(phase - rate*(x+1))//width", n=limit, phase=-19, rate=limit-19, width=83)
    return tuple(rows)
