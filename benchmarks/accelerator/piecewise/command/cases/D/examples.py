"""Net receipts after promotional discounts and returns."""


def cases():
    # Price in millionths of a cent. Over the final 1001 orders, the
    # discount grows quadratically from zero to 800 cents before rounding.
    start, last = 198999, 199999
    offset = ("-", "x", start)
    rebate = ("if", "<=", 1, -start-last, start*last,
              ("*", 800, ("*", offset, offset)), 0)
    price = ("-", ("*", 2995, 1000000), rebate)
    # A recalled lot is fully refunded and costs 275 cents per return.
    lo, hi = 199341, 199621
    recall = ("if", "<=", 1, -lo-hi, lo*hi, ("*", -275, 1000000), price)

    # Weight each possible purchase nanosecond by x+1 as demand rises.
    # The flash sale runs from twelve hours to one hour before closing.
    n, hour = 10**15, 3600 * 10**9
    before, stop = n - 12*hour - 1, n - hour
    offer = ("if", ">", -1, before+stop, -before*stop, 2600, 3200)
    # Returns rise after the shipping cutoff and cost 390 cents each.
    kept = ("if", ">=", 0, 1, 5*hour-n, 84, 96)
    net = ("-", ("*", kept, offer), ("*", 390, ("-", 100, kept)))
    # Divide this numerator by 100 times the weight sum for expected cents.
    forecast = ("*", ("+", "x", 1), net)
    return (("recall", 200000, recall), ("forecast", n, forecast))
