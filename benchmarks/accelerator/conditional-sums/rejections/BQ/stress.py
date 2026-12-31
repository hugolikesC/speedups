"""Small pricing requests with nearly matching parameter names."""


_FEES = (
    "sum(base_fee + step_2*x if band_a*x*x + band_b*x + band_c <= 0 "
    "else flat__fee for x in range(n))"
)
_SLOTS = (
    "sum(slot_fee_ if plot__a*x*x + plot_b*x + plot_3 == 0 "
    "else 2*x + base_0 for x in range(n))"
)


def _fees():
    return {"n": 7, "band_a": 1, "band_b": -6, "band_c": 8,
            "base_fee": 12, "step_2": 3, "flat__fee": 5}


def _slots():
    return {"n": 5, "plot__a": 1, "plot_b": -2, "plot_3": 1,
            "slot_fee_": 1000000, "base_0": 3}


def cases():
    return (
        ("extra", _FEES, dict(_fees(), basefee=12)),
        ("prefix", _FEES, dict(_fees(), band_=1)),
        ("leading",
         "sum(_base_fee + step_2*x if band_a*x*x + band_b*x + band_c <= 0 "
         "else flat__fee for x in range(n))",
         {"n": 7, "band_a": 1, "band_b": -6, "band_c": 8,
          "_base_fee": 12, "step_2": 3, "flat__fee": 5}),
        ("absent",
         "sum(slot_price if curve_a*x*x + curve_b*x + curve_c < 0 "
         "else after_5 for x in range(n))",
         {"n": 4, "curve_a": 1, "curve_b": -1, "curve_c": -10, "slot_price": 6}),
        ("shared",
         "sum(slot_fee_ if plot__a*x*x + plot_b*x + plot__a == 0 "
         "else 2*x + base_0 for x in range(n))",
         {"n": 5, "plot__a": 1, "plot_b": -2, "slot_fee_": 1000000, "base_0": 3}),
        ("stopuse",
         "sum(slot_fee_ if plot__a*x*x + plot_b*x + plot_3 == 0 "
         "else 2*n + base_0 for x in range(n))",
         _slots()),
        ("flag", _FEES, dict(_fees(), n=True)),
        ("limit", _SLOTS, dict(_slots(), slot_fee_=1000001)),
    )


def positive():
    return (
        ("fees", _FEES, _fees(), 83),
        ("slots", _SLOTS, _slots(), 1000030),
    )
