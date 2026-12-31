"""Parameter membership and value checks for two pricing rules."""


def _tariff():
    source = (
        "sum((base_fee + x if curve*x*x + tilt*x + level <= 0 else flat_fee) "
        "for x in range(n))"
    )
    params = dict(n=10, base_fee=7, flat_fee=19, curve=1, tilt=-8, level=12)
    return source, params


def _dispatch():
    source = (
        "sum((rush_rate*x if rise*x*x + slope*x + shift < 0 else "
        "(inspect_fee if peak*x*x + drift*x + notch == 0 else basic_fee)) "
        "for x in range(n))"
    )
    params = dict(n=9, rush_rate=4, inspect_fee=13, basic_fee=11,
                  rise=1, slope=-8, shift=7, peak=1, drift=-16, notch=64)
    return source, params


def _omit(params, name):
    return {key: value for key, value in params.items() if key != name}


def cases():
    tariff, rates = _tariff()
    dispatch, fees = _dispatch()
    waived = (
        "sum(0*reserve + (base_fee + x if curve*x*x + tilt*x + level <= 0 "
        "else flat_fee) for x in range(n))"
    )
    return (
        ("nostop", tariff, _omit(rates, "n")),
        ("notchgap", dispatch, _omit(fees, "notch")),
        ("hiddenfee", dispatch, _omit(fees, "inspect_fee") | {"n": 8}),
        ("zeroterm", waived, rates.copy()),
        ("extrabase", tariff, rates | {"base": 7}),
        ("emptyextra", dispatch, fees | {"n": 0, "storage": 0}),
        ("halfrate", dispatch, fees | {"rush_rate": 4.5}),
        ("overlimit", tariff, rates | {"tilt": -(10**30 + 1)}),
    )


def positive():
    tariff, rates = _tariff()
    dispatch, fees = _dispatch()
    return (
        ("tariff", tariff, rates, 150),
        ("dispatch", dispatch, fees, 126),
    )
