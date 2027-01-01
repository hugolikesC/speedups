"""Batch charges with rate changes near the ends of the billing period."""


def cases():
    limit = 10**30

    # Discount the first two shipments. At shipment one the discount
    # test is still -1, while the setup fee test is exactly zero.
    discount = ("if", "<", limit, -limit, -1, -25, 0)
    setup = ("if", "==", -limit, limit - 1, 1, 85, 0)
    opening = ("+", ("*", ("+", 2, "x"), ("+", 140, discount)), setup)

    # Only the final two tickets meet the downward parabola at zero.
    # The linear test separates the last credit from the previous charge.
    end = 199_998
    scale = limit // (end * (end - 1))
    slope = limit // end
    adjustment = ("if", "<", 0, -slope, slope * end - 1, -17, 5)
    closing = ("if", ">=", -scale, scale * (2*end - 1),
               -scale * end * (end - 1), adjustment, 0)

    # The two rate tests leave opposite unit residuals at x=0 and
    # again at their respective late changeovers, one batch apart.
    n = 10**15
    crews = ("if", ">", n, -n * (n - 2), 1, 4, 1)
    rate = ("if", "<", -n, n * (n - 1), -1, -11, 9)
    shifts = ("*", crews, rate)

    # A handling allowance covers positions zero and one. The subsequent
    # reconciliation counts ordered pairs only at a penultimate double root.
    r = 10**12 + 37
    k = limit // (r * r)
    pairs = ("*", "x", ("+", "x", 1))
    audit = ("if", "!=", k, -2*k*r, k*r*r, 0, pairs)
    handling = ("if", ">=", 0, 1 - limit, limit, ("-", 52, "x"), audit)

    return (
        ("opening", 17, opening),
        ("closing", end + 1, closing),
        ("shifts", n, shifts),
        ("handling", r + 2, handling),
    )
