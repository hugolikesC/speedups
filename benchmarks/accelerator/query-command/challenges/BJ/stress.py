"""Synthetic reconciliation queries with opposite terms after distribution."""


def cases():
    batches = (
        (1000000, -2, 900000, 31000),
        (1000000, -2, 900000, 31000),
        (995500, 3, 800000, 62500),
        (900000, 0, -900000, 800000),
    )
    # Subtracting the linear estimate leaves the squared change times both weights.
    residual = (
        "quadratic cost residual",
        "sum((batch[0] + batch[1]) * (batch[0] + batch[1]) * batch[2] * batch[3] - batch[0] * (batch[0] + 2 * batch[1]) * batch[3] * batch[2] for batch in batches)",
        {"batches": batches},
        2 * 4 * 900000 * 31000 + 9 * 800000 * 62500,
    )

    prices = (
        (7, 600000, 250000, 800000),
        (7, 600000, 250000, 800000),
        (9, 500000, -300000, 975000),
        (11, 1000, 10, 1),
    )
    volumes = (
        (9, 200000, 400000, 25000),
        (7, 600000, -500000, 60000),
        (7, 300000, -160000, 12500),
        (12, 0, 1, 1),
    )
    # Only the product of the two changes remains for each matching item.
    interaction = (
        "price volume interaction",
        "sum(((price[1] + price[2]) * (volume[1] + volume[2]) - price[1] * volume[1] - volume[2] * price[1] - volume[1] * price[2]) * price[3] * volume[3] for price in prices for volume in volumes if volume[0] == price[0])",
        {"prices": prices, "volumes": volumes},
        2 * 250000 * 800000 * (-500000 * 60000 - 160000 * 12500)
        - 300000 * 975000 * 400000 * 25000,
    )

    readings = (
        (10, 1000000, -32768, 32768),
        (10, 1000000, -32768, 32768),
        (20, 960000, -32768, 32768),
        (30, 990000, -32768, 32768),
    )
    factors = (
        (10, 32768, 32768, 1),
        (20, 32768, 32768, 2),
        (30, 32768, 32768, 3),
        (30, 32768, 32768, 3),
    )
    # The strict cutoff admits 3, 3, 2 and 0 matches, each worth -2**60.
    correction = (
        "strict cutoff correction",
        "sum((reading[1] + reading[2]) * reading[3] * factor[1] * factor[2] - factor[2] * reading[1] * factor[1] * reading[3] for reading in readings for factor in factors if reading[0] < factor[0])",
        {"readings": readings, "factors": factors},
        -(1 << 63),
    )

    carriers = ((2, 900000, 500000, 0), (3, 800000, 100000, 0))
    pulses = (
        (2, 1000000, 1000000, 0),
        (3, 800000, 500000, 3),
        (4, 600000, 700000, 4),
    )
    frames = ((3, 2, 0, 0), (4, 3, 0, 0), (4, 3, 0, 0))
    # The difference of the two squares is four times the cross product.
    # Pulse 3 admits only the first carrier. Pulse 4 admits both.
    first = 900000 * 500000
    second = 800000 * 100000
    power = (
        "paired signal energy",
        "sum(((carrier[1] + pulse[1]) * (carrier[1] + pulse[1]) - (carrier[1] - pulse[1]) * (carrier[1] - pulse[1])) * carrier[2] * pulse[2] * frame[1] for carrier in carriers for pulse in pulses if pulse[0] > carrier[0] for frame in frames if frame[0] >= pulse[3])",
        {"carriers": carriers, "pulses": pulses, "frames": frames},
        4 * (first * 800000 * 500000 * 8 + (first + second) * 600000 * 700000 * 6),
    )

    machines = ((7, 96000, 4000, 999000), (8, 80000, 20000, 850000))
    loads = ((8, 95000, 5000, 2), (7, 90000, 10000, 1), (7, 90000, 10000, 1))
    calendars = ((1, 240, 10, 9), (2, 250, 20, 12))
    shifts = ((1, 400, 80, 10), (2, 430, 50, 11))
    # Both tariffs contain the same base charge. Their surcharges change by
    # +1 for two 250-day schedules and -1 for one 270-day schedule.
    tariff = (
        "tariff change at 64 terms",
        "sum((machine[1] + machine[2]) * (load[1] + load[2]) * (calendar[1] + calendar[2]) * (shift[1] + shift[2]) * (machine[3] + shift[3]) - (shift[2] + shift[1]) * (calendar[2] + calendar[1]) * (load[1] + load[2]) * (machine[2] + machine[1]) * (calendar[3] + machine[3]) for machine in machines for load in loads if load[0] == machine[0] for calendar in calendars if calendar[0] == load[3] for shift in shifts if shift[0] == calendar[0])",
        {"machines": machines, "loads": loads, "calendars": calendars, "shifts": shifts},
        100000 * 100000 * 480 * (2 * 250 - 270),
    )

    lots = (
        (11, 900000, 32768, 32768),
        (11, 900000, 32768, 32768),
        (11, 995000, 32768, 32768),
        (22, 960000, 32768, 32768),
    )
    quotes = ((11, 32768, 32768, 1), (22, 32768, 32768, 0), (33, 32768, 32768, 0))
    # The three outside quotes reach 1, 3 and 4 lots. The fee applies once.
    fee = (
        "outside quote fee",
        "sum((lot[1] + lot[2]) * lot[3] * quote[1] * quote[2] - quote[2] * lot[1] * quote[1] * lot[3] - quote[3] for lot in lots for quote in quotes if lot[0] != quote[0])",
        {"lots": lots, "quotes": quotes},
        (1 << 63) - 1,
    )

    balances = ((3, -999999, 800000, 0), (4, 1000000, -900000, 0))
    revisions = ((4, 200000, 500000, 0), (3, -600000, 300000, 0))
    scenarios = ((0, -1000000, 0, 0), (1, 700000, 0, 0))
    # Difference of squares reconciles exactly, even for signed balances.
    identity = (
        "balance reconciliation",
        "sum(((balance[1] - revision[1]) * (balance[1] + revision[1]) - balance[1] * balance[1] + revision[1] * revision[1]) * balance[2] * revision[2] * scenario[1] for balance in balances for revision in revisions if revision[0] <= balance[0] for scenario in scenarios)",
        {"balances": balances, "revisions": revisions, "scenarios": scenarios},
        0,
    )

    # The permit is required even though it contributes no numeric field.
    unavailable = (
        "no permitted routes",
        "sum(((parcel[1] + parcel[2]) * (route[1] + route[2]) - route[2] * (parcel[2] + parcel[1])) * route[3] * parcel[3] for parcel in parcels for route in routes if route[0] >= parcel[0] for permit in permits if permit[0] == route[0])",
        {
            "parcels": ((2, 800000, -300000, 900000), (1, 750000, 120000, 800000)),
            "routes": ((2, 900000, 700000, 500000), (3, 900000, 700000, 500000)),
            "permits": (),
        },
        0,
    )
    return residual, interaction, correction, power, tariff, fee, identity, unavailable
