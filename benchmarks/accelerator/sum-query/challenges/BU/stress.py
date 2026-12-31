"""Exact integer comprehension cases at the signed literal limits."""


def cases():
    credits = ((7, 1, -3, 0), (7, 1, -3, 0), (9, 4, 0, 1))
    yield (
        "flatcredit",
        "sum(-1000000 * 1000000 * 1000000 * 1000000 for credit in credits)",
        {"credits": credits},
        sum(-1000000 * 1000000 * 1000000 * 1000000 for credit in credits),
    )

    packets = ((-1000000, 1000000, 5, 0), (1000000, -1000000, 6, 0))
    fees = ((-1000000, 0, 1, 3), (-1000000, 0, 1, 3), (-1000000, 1, 2, 3), (0, -4, 1, 0))
    yield (
        "carry",
        "sum(1000000 * 1000000 * 1000000 * packet[1] + fee[1] for packet in packets for fee in fees if fee[0] == packet[0])",
        {"packets": packets, "fees": fees},
        sum(
            1000000 * 1000000 * 1000000 * packet[1] + fee[1]
            for packet in packets
            for fee in fees if fee[0] == packet[0]
        ),
    )

    tickets = ((0, -1000000, 9, 1), (2, 75, 2, 0))
    entries = ((0, 1000000, -1, 12), (1, -1000000, 0, 13), (-1, 0, 5, 13))
    yield (
        "nearzero",
        "sum((1000000 - ticket[1]) * (1000000 - ticket[1]) * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 * entry[1] + entry[2] for ticket in tickets for entry in entries if ticket[0] <= entry[0])",
        {"tickets": tickets, "entries": entries},
        sum(
            (1000000 - ticket[1]) * (1000000 - ticket[1])
            * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 * entry[1] + entry[2]
            for ticket in tickets
            for entry in entries if ticket[0] <= entry[0]
        ),
    )

    stocks = ((1000000, -1000000, 7, 0), (1000000, -1000000, 7, 0))
    rates = ((1000000, -1000000, 8, 4), (900000, -700000, 7, 4))
    scales = ((1000000, -1000000, 0, 4), (-1000000, 500000, 0, 4), (2, 3, 0, 5))
    yield (
        "branches",
        "sum((stock[0] + 1000000) * (stock[1] - 1000000) * (rate[0] - (-1000000)) * (rate[1] + (-1000000)) * (scale[0] + 1000000) * (scale[1] - 1000000) * -1000000 for stock in stocks for rate in rates if rate[2] != stock[2] for scale in scales if rate[3] == scale[3])",
        {"stocks": stocks, "rates": rates, "scales": scales},
        sum(
            (stock[0] + 1000000) * (stock[1] - 1000000)
            * (rate[0] - (-1000000)) * (rate[1] + (-1000000))
            * (scale[0] + 1000000) * (scale[1] - 1000000) * -1000000
            for stock in stocks
            for rate in rates if rate[2] != stock[2]
            for scale in scales if rate[3] == scale[3]
        ),
    )

    lots = ((-1000000, 3, 4, 1), (1000000, -4, 5, 1), (-1000000, 3, 4, 1), (0, 1, 5, 0))
    yield (
        "residual",
        "sum((lot[0] * 1000000 * 1000000 * 1000000 + lot[1]) * (lot[0] * 1000000 * 1000000 * 1000000 - lot[1]) - (lot[0] * 1000000 * 1000000 * 1000000) * (lot[0] * 1000000 * 1000000 * 1000000) for lot in lots)",
        {"lots": lots},
        sum(
            (lot[0] * 1000000 * 1000000 * 1000000 + lot[1])
            * (lot[0] * 1000000 * 1000000 * 1000000 - lot[1])
            - (lot[0] * 1000000 * 1000000 * 1000000)
            * (lot[0] * 1000000 * 1000000 * 1000000)
            for lot in lots
        ),
    )

    east = ((1000000, 2, 0, 0), (1000000, 2, 0, 0))
    west = ((-500000, 3, 2, 1), (-500000, 4, 2, 1))
    north = ((750000, 4, 0, 1), (250000, 5, 0, 1))
    south = ((-1000000, 1, 2, 0), (0, 1, 3, 0))
    inner = ((1000000, 0, 0, 1),)
    outer = ((600000, 3, 1, 5), (400000, 4, 1, 7))
    upper = ((800000, 8, 1, 2), (200000, 2, 1, 2))
    lower = ((1000000, 1, 1, 0),)
    yield (
        "wideproduct",
        "sum(-1000000 * (a[0] * b[0] * c[0] * d[0]) * (e[0] * f[0] * g[0] * h[0]) * (1000000 * 1000000 * 1000000 * 1000000 * 1000000) for a in east for b in west for c in north for d in south for e in inner for f in outer for g in upper for h in lower)",
        {"east": east, "west": west, "north": north, "south": south,
         "inner": inner, "outer": outer, "upper": upper, "lower": lower},
        sum(
            -1000000 * (a[0] * b[0] * c[0] * d[0]) * (e[0] * f[0] * g[0] * h[0])
            * (1000000 * 1000000 * 1000000 * 1000000 * 1000000)
            for a in east for b in west for c in north for d in south
            for e in inner for f in outer for g in upper for h in lower
        ),
    )

    bids = ((-1000000, -10, 2, 3), (0, 7, 1, 5), (1000000, 11, 4, 0), (1000000, 11, 4, 0))
    asks = ((-1000000, 10, 0, 5), (0, 6, 0, 4), (1000000, 12, 1, 0))
    yield (
        "cutoff",
        "sum((1000000 * 1000000 - 1) * (bid[1] - ask[1]) * (1000000 * 1000000 + 1) for bid in bids for ask in asks if ask[0] < bid[0])",
        {"bids": bids, "asks": asks},
        sum(
            (1000000 * 1000000 - 1) * (bid[1] - ask[1]) * (1000000 * 1000000 + 1)
            for bid in bids
            for ask in asks if ask[0] < bid[0]
        ),
    )

    docks = ((-1000000, 1, 1, 0), (1000000, 1, 2, 1))
    fares = ((-1000000, 3, 5, 0), (1000000, 7, 4, 1))
    days = ()
    yield (
        "emptytail",
        "sum(1000000 * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 - 1 for dock in docks for fare in fares if fare[0] >= dock[0] for day in days)",
        {"docks": docks, "fares": fares, "days": days},
        sum(
            1000000 * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 * 1000000 - 1
            for dock in docks
            for fare in fares if fare[0] >= dock[0]
            for day in days
        ),
    )
