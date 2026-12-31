"""Staffing costs with quadratic premiums for two planning horizons."""


def cases():
    # Split 200000 hours, retaining at least one in dispatch. Packing has
    # 115000 regular hours and dispatch has 110000. Excess hours cost extra.
    # Divide the sum by 200000 for mean payroll in ten-thousandths of a dollar.
    wages = ("+", ("*", 245000, "x"), ("*", 212500, ("-", 200000, "x")))
    dispatch = ("-", 90000, "x")
    packing = ("-", "x", 115000)
    premium = ("if", "<", 0, 1, -90000, ("*", 3, ("*", dispatch, dispatch)),
               ("if", ">", 0, 1, -115000, ("*", 2, ("*", packing, packing)), 0))
    payroll = ("+", wages, premium)

    # A festival's forecast crew rises from 18 to 39 over seven days,
    # then falls by four per day. The clock counts nanoseconds.
    day = 86400 * 10**9
    d = ("*", 86400, ("*", 1000, 1000000))
    crew = ("if", "<", 0, 1, -7 * day, ("+", ("*", 18, d), ("*", 3, "x")),
            ("-", ("*", 67, d), ("*", 4, "x")))
    # Daily pay starts at 16000 cents with a curved bonus on days 5 to 9.
    # Divide the accumulated numerator by day**4 for total cents.
    base = ("*", 16000, ("*", d, d))
    curve = ("*", ("-", "x", ("*", 5, d)), ("-", ("*", 9, d), "x"))
    bonus = ("if", "<", 1, -14 * day, 45 * day * day, ("*", 250, curve), 0)
    festival = ("*", crew, ("+", base, bonus))

    return (("payroll", 200000, payroll), ("festival", 10**15, festival))
