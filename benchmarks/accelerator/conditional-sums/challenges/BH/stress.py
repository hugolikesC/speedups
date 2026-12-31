"""Parser boundaries for conditional pricing and capacity sums."""


def _full_schedule():
    # Five decisions and six fee bands. The last band deliberately has
    # nineteen left-associated terms, so the deepest leaf has depth 24.
    source = (
        "sum((fee0+fee1+fee2+fee3+fee4 if k0*x*x+k_0*x+k0_ < 0 else "
        "(fee_0+fee_1+fee_2+fee_3+fee_4+fee_5 if k1*x*x+k_1*x+k1_ < 0 else "
        "(fee00+fee01+fee02+fee03+fee04+fee05 if k2*x*x+k_2*x+k2_ < 0 else "
        "(fee0_+fee1_+fee2_+fee3_+fee4_+fee5_ if k3*x*x+k_3*x+k3_ < 0 else "
        "(fee__0+fee__1+fee__2+fee__3+fee__4+fee__5 if k4*x*x+k_4*x+k4_ < 0 else "
        "Fee0+Fee1+Fee2+Fee3+Fee4+Fee5+Fee6+Fee7+Fee8+Fee9+Fee10+Fee11+"
        "Fee12+Fee13+Fee14+Fee15+Fee16+Fee17+Fee18))))) for x in range(n))"
    )
    # These values specify the expected additions independently of the text.
    groups = (
        ("fee0 fee1 fee2 fee3 fee4", (1, 2, 3, 4, 5)),
        ("fee_0 fee_1 fee_2 fee_3 fee_4 fee_5", (-1, -2, -3, -4, -5, -6)),
        ("fee00 fee01 fee02 fee03 fee04 fee05", tuple(range(10, 16))),
        ("fee0_ fee1_ fee2_ fee3_ fee4_ fee5_", tuple(range(21, 27))),
        ("fee__0 fee__1 fee__2 fee__3 fee__4 fee__5", tuple(range(31, 37))),
        ("Fee0 Fee1 Fee2 Fee3 Fee4 Fee5 Fee6 Fee7 Fee8 Fee9 Fee10 Fee11 "
         "Fee12 Fee13 Fee14 Fee15 Fee16 Fee17 Fee18", tuple(range(41, 60))),
    )
    params = {"n": 10}
    bands = []
    for names, values in groups:
        params.update(zip(names.split(), values, strict=True))
        body = values[0]
        for value in values[1:]:
            body = ("+", body, value)
        bands.append(body)
    body = bands[-1]
    for i in range(4, -1, -1):
        offset = -(i + 2) ** 2
        params[f"k{i}"] = 1
        params[f"k_{i}"] = 0
        params[f"k{i}_"] = offset
        body = ("if", "<", 1, 0, offset, bands[i], body)
    return "full-schedule", source, params, (10, body)


def cases():
    horizon = 10**15
    limit = 10**30
    root = horizon - 2
    return (
        (
            "zero-stop",
            "sum((x0 - x_0*x if n0*x*x + n_0*x + n__0 <= 0 else -1000000) "
            "for x in range(n))",
            {"n": 0, "x0": 1_000_000, "x_0": -1_000_000,
             "n0": limit, "n_0": -limit, "n__0": 0},
            (0, ("if", "<=", limit, -limit, 0,
                 ("-", 1_000_000, ("*", -1_000_000, "x")), -1_000_000)),
        ),
        (
            "late-rate",
            "sum((fee01 + fee1*x if zone1*x*x + zone01*x + zone_1 == 0 else fee_1 - x) "
            "for x in range(n))",
            {"n": horizon, "fee01": -7, "fee1": 2, "fee_1": 17,
             "zone1": 1, "zone01": -2 * root, "zone_1": root * root},
            (horizon, ("if", "==", 1, -2 * root, root * root,
                       ("+", -7, ("*", 2, "x")), ("-", 17, "x"))),
        ),
        (
            "token-edges",
            "sum((sum_2 if if1*x*x + else_2*x + for__3 < 0 else range0) * (x - in4) + -9 "
            "for x in range(n))",
            {"n": 31, "sum_2": 17, "if1": -1, "else_2": 10,
             "for__3": -21, "range0": -5, "in4": 2},
            (31, ("+", ("*", ("if", "<", -1, 10, -21, 17, -5), ("-", "x", 2)), -9)),
        ),
        (
            "mixed-case",
            "sum((Tier9*x if A2*x*x+B2*x+C2>=0 else "
            "(tier9-x if a2*x*x+b2*x+c2!=0 else tier_9)) for x in range(n))",
            {"n": 73, "Tier9": 6, "tier9": 5, "tier_9": -4,
             "A2": -(limit // 20), "B2": 3 * limit // 5, "C2": -limit,
             "a2": 1, "b2": -28, "c2": 187},
            (73, ("if", ">=", -5 * 10**28, 6 * 10**29, -10**30, ("*", 6, "x"),
                  ("if", "!=", 1, -28, 187, ("-", 5, "x"), -4))),
        ),
        (
            "two-stages",
            "sum((rate_1_2 - -3 if tier1_*x*x + tier1__*x + tier1___ > 0 else rate_12) "
            "* (rate1_2 if stage__10*x*x + stage_10*x + stage10 <= 0 else -1) "
            "for x in range(n))",
            {"n": 9, "rate_1_2": 7, "rate_12": -8, "rate1_2": 2,
             "tier1_": 1, "tier1__": 0, "tier1___": -4,
             "stage__10": 0, "stage_10": -2, "stage10": 8},
            (9, ("*", ("if", ">", 1, 0, -4, ("-", 7, -3), -8),
                 ("if", "<=", 0, -2, 8, 2, -1))),
        ),
        (
            "degree-eight",
            "sum((x - gate8)*(x - gate_8)*x*x * "
            "((x + gate08)*x*x*x if band_2*x*x + band_02*x + band__2 != 0 else -2) "
            "for x in range(n))",
            {"n": horizon - 1, "gate8": 3, "gate_8": -3, "gate08": 2,
             "band_2": 1, "band_02": -11, "band__2": 30},
            (horizon - 1, ("*",
                ("*", ("*", ("*", ("-", "x", 3), ("-", "x", -3)), "x"), "x"),
                ("if", "!=", 1, -11, 30,
                 ("*", ("*", ("*", ("+", "x", 2), "x"), "x"), "x"), -2))),
        ),
        (
            "shared-tariff",
            "sum((cost_4 + (cost_4*x if p7*x*x + p_7*x + p7_ <= 0 else -5) "
            "if p7*x*x + p_7*x + p7_ >= 0 else cost4__ - cost_4) for x in range(n))",
            {"n": 22, "cost_4": 11, "cost4__": 7, "p7": 1, "p_7": -14, "p7_": 40},
            (22, ("if", ">=", 1, -14, 40,
                  ("+", 11, ("if", "<=", 1, -14, 40, ("*", 11, "x"), -5)),
                  ("-", 7, 11))),
        ),
        _full_schedule(),
    )
