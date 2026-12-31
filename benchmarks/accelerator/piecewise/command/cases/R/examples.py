"""Manufacturing charges with a credit exactly at calibration or alignment."""


def cases():
    # Stamping run in cents. A new die increases the parts per sheet.
    # Within five sheets of the change, inspection uses a squared offset.
    # The calibration sheet alone earns a refund at the new rate.
    k = 120000
    count = ("if", "<", 0, 1, -k, 8, 12)
    offset = ("-", "x", k)
    price = ("if", "<=", 1, -2*k, k*k-25, ("+", 7, ("*", offset, offset)), 35)
    sign = ("if", "==", 1, -2*k, k*k, -1, 1)
    press = ("*", ("*", count, price), sign)

    # Sum handoff fees in microdollars over possible nanosecond start times.
    # A synchronized line transfer earns one dollar. Otherwise squared timing
    # error is capped at one microsecond squared, with triple rates for delays.
    n = 10**15
    target = n - 750000
    horizon = ("*", 1000, ("*", 1000000, 1000000))
    error = ("-", ("+", "x", 750000), horizon)
    capped = ("if", "<", 1, -2*target, target*target-1000000,
              ("*", error, error), 1000000)
    rate = ("if", ">", 0, 1, -target, 3, 1)
    transfer = ("if", "!=", -1, 2*target, -target*target,
                ("*", capped, rate), -1000000)

    return (("press", 200000, press), ("handoff", n, transfer))
