"""Large exact charges with long runs of waived or refunded costs."""


def _fourth(value):
    square = ("*", value, value)
    return ("*", square, square)


def _eighth(value):
    fourth = _fourth(value)
    return ("*", fourth, fourth)


def cases():
    # Charge the scaled calibration penalty only at opening and closing.
    scale = ("*", 1000000, 1000000)
    load = ("+", ("*", scale, ("+", "x", 1)), 1)
    waiver = ("if", "<", 1, -63, 0, 0, 7)
    calibration = ("calibration", 64, ("*", _eighth(load), waiver))

    # Two schedules overlap for just one slot. Each side has a large
    # independent fourth-degree capacity when it is available.
    m = 99999
    outgoing = ("if", "<=", 0, 1, -m, _fourth(("*", 999983, "x")), 0)
    incoming = ("if", ">=", 0, 1, -m, _fourth(("+", "x", 101)), 0)
    handoff = ("handoff", 199999, ("*", outgoing, incoming))

    # Matching credits cancel the entire bill up to the last two slots.
    n = 10**15
    units = ("if", "==", 1, 3 - 2*n, (n - 2)*(n - 1), 1, 2)
    gross = _eighth(("+", "x", 2))
    credit = _eighth(("+", units, "x"))
    refund = ("refund", n, ("-", gross, credit))

    # Reverse one large charge in the next slot, keeping a processing fee.
    n = 10**12 + 37
    m = n // 2
    sign = ("if", "==", 0, 1, -m, 1, -1)
    rate = ("if", "<", 1, -2*m - 1, (m - 1)*(m + 2), sign, 0)
    slot = ("if", "<=", 0, 1, -m, ("+", "x", 1), "x")
    cost = ("*", rate, _eighth(("*", 1000000, slot)))
    fee = ("if", "==", 0, 1, -m - 1, 17, 0)
    reversal = ("reversal", n, ("+", cost, fee))
    return calibration, handoff, refund, reversal
