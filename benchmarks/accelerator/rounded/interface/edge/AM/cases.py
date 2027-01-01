"""Round trips to bays under a sloping rail."""

def cases():
    # The dock sits two 180 mm bays to the left and five 75 mm levels below zero.
    # The row lists give the slot selected by hand at each bay.
    def travel(rows, loads):
        return sum(loads[i] * (1470 + 360*i + 150*row)
                   for i, row in enumerate(rows))

    leg = "(180*(x+2) + 75*(5 + (rise*x+offset)//run))"
    back = "(735 + 180*x + 75*((rise*(x+1)+offset-rise)//(+run)))"
    growing = f"sum(2*(2+x)*{leg} for x in range(n))"
    split = f"sum((1+x**2)*({leg}+{back}) for x in range(n))"
    falling = f"sum(2*(8-x)*{leg} for x in range(n))"
    aligned = dict(n=8, rise=3, offset=-6, run=6)
    busy = dict(n=6, rise=5, offset=-7, run=7)
    downhill = dict(n=7, rise=-4, offset=8, run=5)

    return (
        ("Every other bay on a grid line", growing, aligned,
         travel((-1, -1, 0, 0, 1, 1, 2, 2), range(2, 10))),
        ("Outward and return legs regrouped", split, busy,
         travel((-1, -1, 0, 1, 1, 2), (1, 2, 5, 10, 17, 26))),
        ("Descending rail through zero", falling, downhill,
         travel((1, 0, 0, -1, -2, -3, -4), range(8, 1, -1))),
        # The two offsets select identical slots for four bays but differ at bay five.
        ("Different offsets on the return", split.replace("offset-rise", "offset-rise+1"),
         dict(busy, n=4), None),
        ("Bay number rounded twice", growing.replace("rise*x", "rise*(x//2)"),
         aligned.copy(), None),
        ("Cubic loads make travel quartic", split.replace("x**2", "x**3"),
         busy.copy(), None),
    )
