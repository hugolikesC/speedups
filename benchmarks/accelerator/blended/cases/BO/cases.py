"""Deep conditional sums with unreachable charges and clipped schedules."""


def cases():
    limit = 10**15
    block = 10**14
    xy = ("*", "x", "y")

    # The outer tie at -10**30 can occur only on the last day. All
    # earlier exceptions inside that arm are past. Pay x until then.
    charge = ("*", "y", ("*", "y", "y"))
    for i in range(14):
        earlier = limit - 2 - i
        alternative = ("*", i+2, xy) if i < 8 else ("+", "y", i)
        if i % 2:
            charge = ("if", "x", "<=", 0, 1, -earlier, alternative, charge)
        else:
            charge = ("if", "y", ">=", 0, 1, limit*(earlier+1), alternative, charge)
    end = (
        "Last day bypasses earlier rates", limit, -limit, -limit, 1,
        ("if", "y", "==", 0, 1, limit**2, charge, "x"),
        (limit-1)*(limit-2)//2 - limit**6,
    )

    # At positions 2t and 2t+1 the levels are 5t and 5t+3. The outer
    # rules all target skipped levels. Replace just one y by x squared.
    pivot = block // 2
    hit = 5*pivot + 3
    charge = ("if", "y", "!=", 0, 1, -hit, "y", ("*", "x", "x"))
    for i in range(15):
        skipped = 5*(pivot+i) + 2
        charge = ("if", "y", "!=", 0, 1, -skipped, charge, ("*", i+2, "x"))
    gaps = (
        "One reachable level among gaps", 2*block, 5, 1, 2, charge,
        5*block*(block-1) + 3*block - hit + (2*pivot+1)**2,
    )

    # Only the eleven positions on level -k can enter the day table.
    # The first eleven cubes sum to the square of 1+...+11.
    k = 10**13
    start = 11*(k-1)
    tariff = 9999
    for day in range(16, 0, -1):
        tariff = ("if", "x", "<", 0, 1, -start-day, day**3, tariff)
    clipped = (
        "Extra day rates beyond a plateau", 3*block+7, -1, -1, 11,
        ("if", "y", "==", 1, 2*k, k*k, tariff, 0),
        66**2,
    )

    # The left factor ends where the right begins. In each factor the
    # inner exceptions lie strictly outside its own active interval.
    cut = 3*block - 2
    left, right = "x", ("*", "y", "y")
    for i in range(14):
        left = ("if", "y", ">", 0, 1, -block-i, i+1, left)
        right = ("if", "x", "<", 0, 1, i-cut, -i-1, right)
    shared = (
        "Two schedules overlap for one day", 8*block, 1, 2, 3,
        ("*", ("if", "x", "<=", 0, 1, -cut, left, 0),
              ("if", "y", ">=", 0, 1, -block, right, 0)),
        cut * block**2,
    )

    # Both adjacent roots occur, but no integer lies strictly between.
    # The live levels in each group of three sum to -2-12t.
    root = -4*pivot - 2
    unused = ("*", "x", "x")
    for i in range(15):
        unused = ("if", "x", "<", 0, 1, -3*pivot-i, unused, ("+", i, "y"))
    open_gap = (
        "Empty interval between attained levels", 3*block, -4, 3, 3,
        ("if", "y", "<", 1, -2*root-1, root*(root+1), unused, "y"),
        -2*block - 6*block*(block-1),
    )

    # Every negative fraction rounds to -1 here. Each (y+1)(y-j)
    # is exactly zero. Add x through day 48 and subtract x thereafter.
    charge = ("if", "x", ">=", 0, 1, -49, xy, "x")
    for j in range(1, 16):
        other = ("*", j+2, "x")
        if j % 2:
            charge = ("if", "y", "!=", 1, 1-j, -j, other, charge)
        else:
            charge = ("if", "y", ">=", 1, 1-j, -j, charge, other)
    flat = (
        "Negative fractions tie at every gate", 99, 1, -100, 128, charge,
        48*49 - 98*99//2,
    )
    return end, gaps, clipped, shared, open_gap, flat
