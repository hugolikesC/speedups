"""Electricity quotes and a volume-weighted bill forecast."""


def _band(first, last, amount, otherwise=0):
    # Include both endpoints of an eligibility window.
    return ("if", "<=", 1, -first - last, first * last, amount, otherwise)


def cases():
    # Sum battery charging quotes in microdollars for draws of 1 to 200000 W.
    # Two discounts per Wh stack. At least 50 kW idle earns a capacity credit.
    watts = ("+", "x", 1)
    hours = ("if", "<", 0, 1, -80000, 4, 2)
    discounts = ("+", _band(24999, 99999, 19), _band(59999, 139999, 13))
    energy = ("*", ("*", watts, hours), ("-", 145, discounts))
    credit = ("if", "<", 0, 1, -150000, ("*", 12, ("-", 200000, watts)), 0)
    quotes = ("-", energy, credit)

    # Annual deliveries of 1 through n mWh, up to 1 TWh. Rates in nanodollars per mWh.
    # The larger discount takes priority. A capacity rebate applies independently.
    n = 10**15
    q = n // 4
    discount = _band(q, 3 * q - 1, 22, _band(2 * q, n - 1, 9))
    rebate = _band(2 * q, n - 1, 6)
    marginal = ("-", ("if", ">=", 0, 1, -3 * q, 134, 119), ("+", discount, rebate))
    # Delivery j has weight 2j. Unit x occurs in bills j=x+1 through n.
    # Summing their weights gives (n-x)(n+x+1). Divide the total by n(n+1) for the mean.
    cap = ("*", 1000000, ("*", 1000000, 1000))
    weight = ("*", ("-", cap, "x"), ("+", cap, ("+", "x", 1)))
    return (("charging", 200000, quotes), ("forecast", n, ("*", weight, marginal)))
