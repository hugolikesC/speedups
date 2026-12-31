def cases():
    # A bench test logs one sample per millisecond. Microamps times
    # microvolts over one such interval gives energy in femtojoules.
    # The two calibration schedules coincide at the current peak.
    peak, last = 100_000, 199_999
    ramp = ("if", "<", 0, 1, -peak, ("+", 5_000, "x"), ("-", 205_000, "x"))
    amps = ("if", "==", 1, -peak - last, peak * last, 20_000, ramp)
    volts = ("if", "!=", 1, -peak, 0, ("-", 900_000, "x"), 650_000)
    energy = ("*", amps, volts)

    # An archive queue grows by one byte per nanosecond, then drains
    # by three. Sum recorded occupancy in byte-nanoseconds.
    n = 10**15
    turn = 3 * n // 4
    duration = ("*", 100_000, ("*", 100_000, 100_000))
    drain = ("*", 3, ("-", duration, "x"))
    queue = ("if", "<=", 0, 1, -turn, "x", drain)

    # The logger repeats its previous reading one tick before and one
    # tick after the turn. The corrections have opposite signs.
    change = ("if", "<", 0, 1, -turn, -1, 3)
    correction = ("if", "==", 1, -2 * turn, turn * turn - 1, change, 0)
    recorded = ("+", queue, correction)

    return (("bench", 200_000, energy), ("archive", n, recorded))
