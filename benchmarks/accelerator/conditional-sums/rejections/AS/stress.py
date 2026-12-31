"""Parameter dictionaries for synthetic daily price schedules."""

_SINGLE = "sum((sale if a*x*x + b*x + c <= 0 else regular) for x in range(n))"
_SHIFTED = "sum((sale if a*x*x + b*x + c <= 1 else regular) for x in range(n))"
_SERVICES = (
    "sum((u1 if a1*x*x + b1*x + c1 <= 0 else v1) + "
    "(u2 if a2*x*x + b2*x + c2 <= 0 else v2) + "
    "(u3 if a3*x*x + b3*x + c3 <= 0 else v3) + "
    "(u4 if a4*x*x + b4*x + c4 <= 0 else v4) + "
    "(u5 if a5*x*x + b5*x + c5 <= 0 else v5) + "
    "(u6 if a6*x*x + b6*x + c6 <= 0 else v6) + "
    "(u7 if a7*x*x + b7*x + c7 <= 0 else v7) + "
    "(u8 if a8*x*x + b8*x + c8 <= 0 else v8) + "
    "(u9 if a9*x*x + b9*x + c9 <= 0 else v9) + "
    "(u10 if a10*x*x + b10*x + c10 <= 0 else v10) + "
    "(u11 if a11*x*x + b11*x + c11 <= 0 else v11) + "
    "(u12 if a12*x*x + b12*x + c12 <= 0 else v12) + "
)
_AT_LIMIT = _SERVICES + "(7 if a13*x*x + b13*x + c13 <= 0 else 0) for x in range(n))"
_OVER_LIMIT = _SERVICES + "(u13 if a13*x*x + b13*x + c13 <= 0 else 0) for x in range(n))"


def _single():
    return {"n": 7, "a": 1, "b": -6, "c": 5, "sale": 8, "regular": 12}


def _prices():
    # Each item has a three-day window centred on its service number.
    prices = {"n": 15}
    for i in range(1, 14):
        prices[f"a{i}"] = 1
        prices[f"b{i}"] = -2 * i
        prices[f"c{i}"] = i * i - 1
        if i <= 12:
            prices[f"u{i}"] = 10 + i
            prices[f"v{i}"] = 15 + i
    return prices


def cases():
    return (
        ("empty", _SINGLE, {}),
        ("overfull", _OVER_LIMIT, dict(_prices(), u13=7)),
        ("extra", _SINGLE, dict(_single(), rebate=0)),
        ("unseen", _SINGLE, {"n": 1, "a": 1, "b": -6, "c": 5, "regular": 12}),
        ("floatprice", _AT_LIMIT, dict(_prices(), u7=17.0)),
        ("pricebound", _AT_LIMIT, dict(_prices(), v12=1000001)),
        ("coefficient", _AT_LIMIT, dict(_prices(), b8=-(10**30 + 1))),
        ("threshold", _SHIFTED, _single()),
    )


def positive():
    # Five sale days and two full-price days. The service schedule has
    # twelve three-day discounts and a three-day dispatch fee.
    return (
        ("week", _SINGLE, _single(), 5 * 8 + 2 * 12),
        ("capacity", _AT_LIMIT, _prices(), 15 * 258 - 12 * 3 * 5 + 3 * 7),
    )
