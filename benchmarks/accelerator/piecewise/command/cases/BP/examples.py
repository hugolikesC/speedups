"""Quality and billing totals across a change of supplier."""


def cases():
    # Panel thickness error in fixed units depends on roller age.
    # The second supplier starts with a fresh roller at index 120000.
    used = ("+", "x", 2000)
    fresh = ("-", "x", 120000)
    old_error = ("-", ("*", used, used), 900000)
    new_error = ("-", ("*", fresh, ("+", fresh, 400)), 150000)
    error = ("if", "<", 0, 1, -120000, old_error, new_error)
    # Four inspections per panel near changeover. Fourth powers penalize outliers.
    inspections = ("if", "<=", 1, -240000, 119500 * 120500, 4, 1)
    square = ("*", error, error)
    panels = ("*", inspections, ("*", square, square))

    # Sum squared storage bills over all byte demands below one petabyte.
    # Supplier A charges 1200 cents per TB up to 600 TB. Supplier B bills
    # 1600z + z² cents for z excess TB and adds 25000 cents above 900 TB total.
    # Scale each bill by the square of the number of bytes per TB.
    tb = ("*", 1000000, 1000000)
    basic = ("*", 1200, ("*", "x", tb))
    excess = ("-", "x", ("*", 600, tb))
    surcharge = ("if", ">", 0, 1, -900 * 10**12, 25000, 0)
    fixed = ("*", ("+", 720000, surcharge), ("*", tb, tb))
    bill = ("+", fixed, ("*", excess, ("+", ("*", 1600, tb), excess)))
    storage = ("if", "<=", 0, 1, -600 * 10**12,
               ("*", basic, basic), ("*", bill, bill))

    return (("panels", 200000, panels), ("storage", 10**15, storage))
