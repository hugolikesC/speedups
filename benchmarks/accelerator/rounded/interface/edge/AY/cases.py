"""Fit complete light bars into horizontal rows of a sign."""


def cases():
    # Two equal margins leave exact fits at row indices 3 and 7.
    margins = ("sum(fix*((base+step*x-2*rim)//bar) + "
               "weight*(base-2*rim+x*step-bar*((x*step+base-rim-rim)//bar))**2 "
               "for x in range(n))")
    frame = dict(n=8, base=45, step=3, rim=3, bar=12, fix=7, weight=3)
    fitted = 0
    for width in range(39, 61, 3):
        bars, gap = divmod(width, 12)
        fitted += 7 * bars + 3 * gap * gap

    # The width change relative to five installed bars passes below zero.
    # Compute the reference from the positive physical width instead.
    changes = ("sum(move*((delta+step*x)//bar)**2 + "
               "weight*(delta+step*x-bar*((delta+x*step)//bar))**2 for x in range(n))")
    taper = dict(n=11, delta=7, step=-3, bar=10, move=9, weight=2)
    retrofit = 0
    for width in range(57, 26, -3):
        bars, gap = divmod(width, 10)
        retrofit += 9 * (bars - 5)**2 + 2 * gap**2

    # A cubic gap penalty gives the widest dark edges more weight.
    cubic = ("sum((width+rise*x-((rise*x+width)//span)*span)**3 "
             "+ clips*((width+rise*x)//span) for x in range(n))")
    flare = dict(n=8, width=36, rise=5, span=13, clips=4)
    score = 0
    for width in range(36, 76, 5):
        bars, gap = divmod(width, 13)
        score += gap * gap * gap + 4 * bars

    return (
        ("Equal margins", margins, frame, fitted),
        ("Signed retrofit", changes, taper, retrofit),
        ("Cubic gap", cubic, flare, score),
        ("Different offsets", margins.replace("-rim-rim", "-rim-rim+1"), frame.copy(), None),
        ("Variable divisor", changes.replace("//bar", "//(bar+x)"), taper.copy(), None),
        ("Named exponent", cubic.replace("**3", "**degree"), dict(flare, degree=3), None),
    )
