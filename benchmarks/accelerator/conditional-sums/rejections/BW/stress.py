"""Order counts, pack quantities and price parameters for two shop offers."""

_ORDERS = "sum(units*(sale if qa*x*x + qb*x + qc <= 0 else regular) + fee for x in range(n))"
_OVERSHOOT = "sum(units*(sale if qa*x*x + qb*x + qc <= 0 else regular) + fee for x in range(n*units))"
_PACKS = "sum(packs*(base + step*x if sa*x*x + sb*x + sc > 0 else flat) for x in range(n))"
_REPEATED = "sum(packs*(base + step*x if sa*x*x + sb*x + sb > 0 else flat) for x in range(n))"


def _orders():
    return dict(n=7, units=3, sale=4, regular=9, fee=2, qa=1, qb=-6, qc=8)


def _packs():
    return dict(n=8, packs=4, base=5, step=2, flat=12, sa=1, sb=-5, sc=4)


def cases():
    missing = _orders()
    missing["n"] = 2
    del missing["sale"]
    repeated = _packs()
    del repeated["sc"]
    return (
        ("overcount", _ORDERS, dict(_orders(), n=10**15 + 1)),
        ("missingrate", _ORDERS, missing),
        ("sparequantity", _ORDERS, dict(_orders(), quantity=3)),
        ("doublestop", _OVERSHOOT, _orders()),
        ("flagpacks", _PACKS, dict(_packs(), packs=True)),
        ("manypacks", _PACKS, dict(_packs(), packs=1000001)),
        ("widecoef", _PACKS, dict(_packs(), sa=10**30 + 1)),
        ("sharedname", _REPEATED, repeated),
    )


def positive():
    return (
        ("orders", _ORDERS, _orders(), 158),
        ("packs", _PACKS, _packs(), 416),
    )
