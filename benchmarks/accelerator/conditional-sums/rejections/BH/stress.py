"""Single-fault comparisons with ordinary service-price branches."""


def positive():
    window = (
        "sum((4*x + setup if qa*x*x + qb*x + qc < 0 else hold) "
        "+ (rush if ra*x*x + rb*x + rc == 0 else 0) for x in range(n))"
    )
    rates = {"n": 8, "setup": 7, "hold": 2, "rush": 3,
             "qa": 1, "qb": -7, "qc": 10, "ra": 1, "rb": -5, "rc": 4}
    gates = (
        "sum(fee if gate_a*x*x + gate_b*x + gate_c == 0 else "
        "(unit * (x + 1) if ha*x*x + hb*x + hc >= 0 else base) for x in range(n))"
    )
    prices = {"n": 7, "fee": 11, "unit": 3, "base": 5,
              "gate_a": 1, "gate_b": -6, "gate_c": 0, "ha": -1, "hb": 6, "hc": -8}
    return (("window", window, rates, 60), ("gates", gates, prices, 68))


def cases():
    (_, window, rates, _), (_, gates, prices, _) = positive()
    return (
        ("nonzero", window.replace("< 0", "< 1"), rates.copy()),
        ("chain", window.replace("< 0", "< 0 == 0"), rates.copy()),
        ("reused", window.replace("+ qc", "+ qa"),
         {k: v for k, v in rates.items() if k != "qc"}),
        ("reversed", gates.replace(">= 0", "=> 0"), prices.copy()),
        ("cubic", gates.replace("ha*x*x", "ha*x*x*x"), prices.copy()),
        ("missing", gates, {k: v for k, v in prices.items() if k != "hb"}),
        ("boolean", gates, {**prices, "gate_c": False}),
        ("limit", gates, {**prices, "ha": -(10**30 + 1)}),
    )
