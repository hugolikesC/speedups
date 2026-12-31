"""Two totals with short, overlapping changes in production or measurement."""


def cases():
    # Total paper area in square micrometres for a run of square test labels.
    # The side grows by one micrometre per label. Two proofs get three copies
    # each, and a trim allowance widens three blanks starting at the second proof.
    k = 150003
    mid = 2*k + 1
    copies = ("if", "<", 4, -4*mid, mid*mid - 2, 3, 1)
    trim = ("if", ">=", -1, 2*k + 4, -(k+1)*(k+3), 1000, 0)
    side = ("+", ("+", 12000, "x"), trim)
    paper = ("*", copies, ("*", side, side))

    # Sum squared clock errors in attoseconds squared. An idealized clock
    # gains one attosecond per nanosecond. A three-sample transient adds
    # a positive offset once and a negative offset on the two equality roots.
    n = 10**15
    t = n - 3
    offset = ("if", "==", 1, -2*t - 1, t*(t+1), -500000, 250000)
    shifted = ("+", "x", offset)
    clock = ("if", "<", 1, -2*t, t*t - 4,
             ("*", shifted, shifted), ("*", "x", "x"))

    return (("proofs", 200000, paper), ("clock", n, clock))
