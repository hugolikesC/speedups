"""Storage occupancy and the first moment of a power trace."""


def cases():
    # One label file arrives per second. Dispatch clears all files at 200000.
    # Fixed format and thumbnail settings select bytes per file.
    thumbnail = ("if", "!=", 0, 0, 1, 512, 0)
    colour = ("if", ">=", 0, 0, 0, ("+", 3072, thumbnail), 8192)
    plain = ("if", ">", 0, 0, -1, 832, 384)
    size = ("if", "<=", 1, -190000, 40000 * 150000, colour, plain)
    # The final orders also retain a backup under the selected copy policy.
    copies = ("if", "<", 0, 1, -135000, 1, ("if", "==", 0, 0, 0, 2, 3))
    spool = ("*", ("-", 200000, "x"), ("*", size, copies))

    # Energy centroid numerator in picojoule-ticks for a 1 GHz device.
    # The transition strictly between adjacent ticks has no integer samples.
    unit = 10**14
    k = 5 * unit
    high = ("if", "<=", 0, 0, -2, 720, 910)
    steady = ("if", "<=", 0, 1, -k, 280, high)
    active = ("if", "<", 1, -2*k-1, k*(k+1), 490, steady)
    idle = ("if", "==", 0, 0, 0, 18, 67)
    moment = ("if", "<", 1, -10*unit, 16*unit*unit,
              ("*", "x", active), ("*", "x", idle))

    return (("spool", 200000, spool), ("moment", 10**15, moment))
