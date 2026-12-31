"""Eight small exact analytics queries with repeated keys and zero factors."""


def _stage(first, second_grade=1000000):
    # Two equipment choices per grade. Retention is in parts per million.
    return (
        (0, first, 1, 0),
        (0, 1900000 - first, 2, 0),
        (1, second_grade, 1, 0),
        (1, second_grade, 2, 0),
    )


def cases():
    m = 1000000
    return (
        (
            "idle equipment",
            "sum(bank[1] * bank[2] * tariff[1] * tariff[2] * bank[3] "
            "for bank in fleets for tariff in ratecards if tariff[0] == bank[0])",
            {
                "fleets": ((0, 2000, 864000, 0),) * 4
                + ((1, 2, 0, 1),) * 2 + ((2, 4, 7200, 1),),
                "ratecards": ((0, 500000, m, 0),) * 3
                + ((1, 400, 5, 0),) * 3 + ((2, 0, m, 0),) * 2,
            },
            # Each class has a different zero factor. The disabled bank
            # reaches 864000000000000000000 before the final switch.
            0,
        ),
        (
            "ledger close",
            "sum((entry[1] * entry[2] + entry[3]) * (quote[1] * quote[2] + quote[3]) "
            "for entry in ledger for quote in valuations if entry[0] == quote[0])",
            {
                "ledger": ((-1, m, m, 0), (1, -m, m, 1), (0, m, 1, -m)) * 3,
                "valuations": ((-1, m, m, 0), (1, m, m, 1), (0, m, m, 0)) * 2,
            },
            # Each block contributes m^4 - (m^2 - 1)(m^2 + 1) = 1.
            6,
        ),
        (
            "fees on net zero readings",
            "sum(reading[1] * reading[2] * price[1] * price[2] + charge[1] "
            "for reading in readings for price in prices if reading[0] == price[0] "
            "for charge in levies if charge[0] == reading[0])",
            {
                "readings": (
                    (0, m, 100000, 0), (0, -m, 100000, 0), (0, 0, 500, 0),
                    (1, 20, 100, 0), (1, -20, 100, 0),
                ),
                "prices": ((0, m, m, 0),) * 2 + ((1, 200, 300, 0),) * 3,
                "levies": ((0, 7, 0, 0), (0, 0, 0, 0), (0, -2, 0, 0), (1, 11, 0, 0)),
            },
            # Readings cancel within each class. Every match still pays its fee.
            3 * 2 * (7 - 2) + 2 * 3 * 11,
        ),
        (
            "strict clearance",
            "sum(parcel[1] * parcel[2] * parcel[3] * bay[1] "
            "for parcel in parcels for bay in bays if parcel[0] < bay[0])",
            {
                "parcels": ((10, m, m, m), (20, m, m, m), (30, m, m, m)) * 20,
                "bays": ((10, 7, 0, 0), (20, 0, 0, 0), (30, 3, 0, 0)) * 4,
            },
            # Only the four largest bays have both free capacity and a match.
            # Forty parcels qualify for each. Individual products fit int64.
            40 * 4 * 3 * m**3,
        ),
        (
            "cross region corrections",
            "sum(delta[1] * hub[1] * hub[2] * scale[1] "
            "for delta in adjustments for hub in depots if delta[0] != hub[0] "
            "for scale in multipliers if scale[0] == hub[0])",
            {
                "adjustments": ((0, -m, 0, 0),) * 4
                + ((1, 0, 0, 0),) * 2 + ((2, m, 0, 0),),
                "depots": ((0, m, m, 0),) * 2 + ((1, m, m, 0),) * 3 + ((2, m, m, 0),),
                "multipliers": ((0, m, 0, 0), (1, m, 0, 0), (1, m, 0, 0), (2, 0, 0, 0)),
            },
            # Outside-region quantities total m and -3m at depots 0 and 1.
            # Their respective numbers of depot and scale choices are 2 and 6.
            (2 - 3 * 6) * m**4,
        ),
        (
            "pending approval",
            "sum(mold[1] * mold[2] * mold[3] * (batch[1] - batch[2]) * rebate[1] "
            "for mold in tooling for batch in runs if batch[0] >= mold[0] "
            "for rebate in incentives if rebate[0] <= batch[0] for permit in approvals)",
            {
                "tooling": ((0, m, m, m), (1, m, m, m)) * 2,
                "runs": ((0, m, 0, 0), (1, m, m, 0), (1, 0, m, 0)),
                "incentives": ((0, m, 0, 0), (1, m, 0, 0)),
                "approvals": (),
            },
            # No complete tuple exists even though the permit has no numeric field in use.
            0,
        ),
        (
            "weighted area errors",
            "sum((tile[1] * tile[2] - target[1] * target[2]) "
            "* (tile[1] * tile[2] - target[1] * target[2]) * tile[3] "
            "for tile in samples for target in standards if tile[0] == target[0])",
            {
                "samples": ((0, m - 1, m - 1, 3),) * 2
                + ((0, m, m - 2, 7), (1, m, m, 0), (2, m, 0, 1)),
                "standards": ((0, m, m - 2, 0),) * 3
                + ((0, m - 1, m - 1, 0), (1, 1, 1, 0), (2, 0, m, 0)),
            },
            # The two grade-zero areas differ by one. Six errors weigh
            # three apiece and one weighs seven. Other grades add nothing.
            6 * 3 + 7,
        ),
        (
            "line yield numerator",
            "sum(feed[1] * rinse[1] * mill[1] * sieve[1] * dryer[1] * filler[1] * seal[1] * scan[1] "
            "for feed in feedstocks for rinse in rinses if rinse[0] == feed[0] "
            "for mill in mills if mill[0] == rinse[0] for sieve in screens if sieve[0] == mill[0] "
            "for dryer in dryers if dryer[0] == sieve[0] for filler in fillers if filler[0] == dryer[0] "
            "for seal in sealers if seal[0] == filler[0] for scan in inspections if scan[0] == seal[0])",
            {
                "feedstocks": ((0, 2000, 1, 0), (0, 0, 2, 0), (1, m, 1, 0), (1, m, 2, 0)),
                "rinses": _stage(900000),
                "mills": _stage(910000),
                "screens": _stage(920000),
                "dryers": _stage(930000),
                "fillers": _stage(940000),
                "sealers": _stage(950000),
                "inspections": _stage(960000, 0),
            },
            # Grade one fails inspection. Grade zero starts with 2000 units
            # and the two options at each of seven stages sum to 1900000.
            2000 * 1900000**7,
        ),
    )
