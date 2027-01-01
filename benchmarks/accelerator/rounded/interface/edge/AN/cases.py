"""Fitted cases for cube models made of whole blocks."""


def cases():
    # The taller lid leaves a square footprint. The edge reaches two
    # blocks exactly at the second size. The cubic coefficient is 100**3.
    lid = ("sum((block*((start+step*x)//block)+2*wall)**2 * "
           "(block*((x*step+start)//block)+wall+lid) for x in range(n))")
    fit = {"n": 5, "start": 199, "step": 1, "block": 100, "wall": 2, "lid": 3}
    packed = sum((edge+4)**2 * (edge+5) for edge in (100, 200, 200, 200, 200))

    # Subtract the cavity using the same dimensions in half millimetres.
    # The two cubic terms cancel before the final coefficient limit applies.
    shell = ("sum((block*((start+step*x)//block)+2*wall)**3 - "
             "(block*((2*start+2*step*x)//(2*block)))**3 for x in range(n))")
    thick = {"n": 13, "start": 202, "step": 17, "block": 101, "wall": 2}
    material = sum((edge+4)**3 - edge**3 for edge in (202,)*6 + (303,)*6 + (404,))

    # A shrinking allowance drops one block immediately below zero.
    shrink = "sum((base+block*((offset-step*x)//block)+2*wall)**3 for x in range(n))"
    trim = {"n": 8, "base": 32, "offset": 4, "step": 2, "block": 8, "wall": 2}
    adjusted = sum(edge**3 for edge in (36, 36, 36, 28, 28, 28, 28, 20))

    # Different slopes agree on the three observed sizes but remain distinct.
    mismatch = shell.replace("2*step*x", "(2*step+1)*x")
    short = {"n": 3, "start": 40, "step": 1, "block": 10, "wall": 2}
    # Without the subtraction the coefficient of y cubed exceeds one million.
    outer = "sum((block*((start+step*x)//block)+2*wall)**3 for x in range(n))"
    curved = shrink.replace("step*x", "step*x*x")
    return (
        ("raised lid", lid, fit, packed),
        ("shell volume", shell, thick, material),
        ("shrinking allowance", shrink, trim, adjusted),
        ("different slopes", mismatch, short, None),
        ("oversized coefficient", outer, thick.copy(), None),
        ("quadratic numerator", curved, trim.copy(), None),
    )
