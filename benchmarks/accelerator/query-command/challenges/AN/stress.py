"""Exact totals for synthetic catalogs with seven branches per parent."""


def _copies(key, value, count=256):
    return ((key, value, 0, 0),) * count


def _adjustments(fee):
    return _copies(41, 900000, 127) + _copies(42, 900000, 127) + _copies(43, fee, 1)


def _threshold(key, step):
    return tuple(
        (key + offset, step * (10000 + 2 * offset), 0, 0)
        for offset in (-1, 0, 1)
        for _ in range(64)
    )


def _regions(first, second):
    return _copies(1, first, 128) + _copies(2, second, 128)


def cases():
    # Each physical configuration carries one cent of margin. The seven
    # children still contribute their full counts despite no price fields.
    margin = (
        "one cent above signed range",
        "sum(offer[1] - offer[2] for offer in offers"
        " for base in bases if base[0] == offer[0]"
        " for pad in pads if pad[0] == offer[0]"
        " for rail in rails if rail[0] == offer[0]"
        " for pin in pins if pin[0] == offer[0]"
        " for cap in caps if cap[0] == offer[0]"
        " for cord in cords if cord[0] == offer[0]"
        " for seal in seals if seal[0] == offer[0])",
        {
            "offers": tuple((12, 50001 + i, 50000 + i, i) for i in range(128)),
            "bases": _copies(12, 1),
            "pads": _copies(12, 2),
            "rails": _copies(12, 3),
            "pins": _copies(12, 4),
            "caps": _copies(12, 5),
            "cords": _copies(12, 6),
            "seals": _copies(12, 7),
        },
        128 * 256**7,
    )

    # The two volume charges have opposite differences in equal numbers.
    # Only the fixed deduction per configuration remains.
    freight = (
        "signed minimum freight",
        "sum(crate[1] * crate[2] * crate[3] * invoice[1]"
        " - crate[1] * crate[2] * crate[3] * rate[1] - invoice[2]"
        " for invoice in invoices for crate in crates if crate[0] == invoice[0]"
        " for rate in rates if rate[0] == invoice[0]"
        " for route in routes if route[0] == invoice[0]"
        " for dock in docks if dock[0] == invoice[0]"
        " for fork in forks if fork[0] == invoice[0]"
        " for liner in liners if liner[0] == invoice[0]"
        " for shift in shifts if shift[0] == invoice[0])",
        {
            "invoices": ((9, 600000, 128, 0),),
            "crates": ((9, 1800, 900, 1700),) * 256,
            "rates": _copies(9, 200000, 128) + _copies(9, 1000000, 128),
            "routes": _copies(9, 1),
            "docks": _copies(9, 2),
            "forks": _copies(9, 3),
            "liners": _copies(9, 4),
            "shifts": _copies(9, 5),
        },
        -(1 << 63),
    )

    # The first two orders cancel across separate keys. The final order
    # has exactly one option at each station.
    reversals = (
        "reversed furniture orders",
        "sum(job[1] * (post[1] + bar[1] + shelf[1] + stay[1] + hinge[1] + screw[1] + foot[1])"
        " for job in jobs for post in posts if post[0] == job[0]"
        " for bar in bars if bar[0] == job[0]"
        " for shelf in shelves if shelf[0] == job[0]"
        " for stay in stays if stay[0] == job[0]"
        " for hinge in hinges if hinge[0] == job[0]"
        " for screw in screws if screw[0] == job[0]"
        " for foot in feet if foot[0] == job[0])",
        {
            "jobs": ((41, 1000000, 0, 0), (42, -1000000, 0, 0), (43, -3, 0, 0)),
            "posts": _adjustments(1),
            "bars": _adjustments(2),
            "shelves": _adjustments(3),
            "stays": _adjustments(4),
            "hinges": _adjustments(5),
            "screws": _adjustments(6),
            "feet": _adjustments(7),
        },
        -3 * 28,
    )

    # The second sheet has no eligible blade. For the first, mean price
    # offsets from the six boundaries are 2, 2, -6, -4, 0 and 0.
    thresholds = (
        "print station cutoffs",
        "sum(sheet[3] + blade[1] + press[1] + roller[1] + ink[1] + mold[1] + finish[1] + rack[1]"
        " for sheet in sheets for blade in blades if blade[0] > sheet[0]"
        " for press in presses if sheet[0] <= press[0]"
        " for roller in rollers if roller[0] < sheet[1]"
        " for ink in inks if sheet[1] >= ink[0]"
        " for mold in molds if mold[0] != sheet[2]"
        " for finish in finishes if sheet[2] == finish[0]"
        " for rack in racks)",
        {
            "sheets": ((100, 200, 5, 5000), (101, 200, 5, 6000)),
            "blades": _threshold(100, 1),
            "presses": _threshold(100, 2),
            "rollers": _threshold(200, 3),
            "inks": _threshold(200, 4),
            "molds": _threshold(5, 5),
            "finishes": _threshold(5, 6),
            "racks": _copies(7, 70000),
        },
        (5000 + 280000 - 6) * 64**3 * 128**3 * 256,
    )

    # Each lot has one usable unit. Distributing six differences yields
    # 64 terms with much larger magnitudes than the final answer.
    usable = (
        "remaining kit choices",
        "sum((carton[1] - carton[2]) * (pouch[1] - pouch[2]) * (tray[1] - tray[2])"
        " * (cup[1] - cup[2]) * (label[1] - label[2]) * (lid[1] - lid[2])"
        " for model in models for carton in cartons if carton[0] == model[0]"
        " for pouch in pouches if pouch[0] == model[0]"
        " for tray in trays if tray[0] == model[0]"
        " for cup in cups if cup[0] == model[0]"
        " for label in labels if label[0] == model[0]"
        " for lid in lids if lid[0] == model[0]"
        " for vendor in vendors if vendor[0] == model[0])",
        {
            "models": ((88, 0, 0, 0),),
            "cartons": ((88, 1000000, 999999, 0),) * 256,
            "pouches": ((88, 940000, 939999, 0),) * 256,
            "trays": ((88, 870000, 869999, 0),) * 256,
            "cups": ((88, 830000, 829999, 0),) * 256,
            "labels": ((88, 750000, 749999, 0),) * 256,
            "lids": ((88, 980000, 979999, 0),) * 256,
            "vendors": _copies(88, 7),
        },
        256**7,
    )

    # Hubs 1 and 2 have 128 options per service. Hub 3 excludes none
    # and pays the two mean transport costs over the full product.
    exclusions = (
        "outside region credits",
        "sum(hub[1] * (van[1] + boat[1]) for hub in hubs"
        " for van in vans if van[0] != hub[0]"
        " for boat in boats if boat[0] != hub[0]"
        " for crew in crews if crew[0] != hub[0]"
        " for crane in cranes if crane[0] != hub[0]"
        " for yard in yards if yard[0] != hub[0]"
        " for tug in tugs if tug[0] != hub[0]"
        " for pier in piers if pier[0] != hub[0])",
        {
            "hubs": ((1, 1, 0, 0), (2, -1, 0, 0), (3, -1, 0, 0)),
            "vans": _regions(100000, 300000),
            "boats": _regions(10000, 50000),
            "crews": _regions(1, 2),
            "cranes": _regions(3, 4),
            "yards": _regions(5, 6),
            "tugs": _regions(7, 8),
            "piers": _regions(9, 10),
        },
        (350000 - 110000) * 128**7 - 230000 * 256**7,
    )

    # The final table rules out every otherwise eligible production run.
    missing = (
        "no release slot",
        "sum(run[1] * roll[1] * coat[1] * oven[1] - slot[1] for run in runs"
        " for roll in rolls if roll[0] == run[0]"
        " for coat in coats if coat[0] == run[0]"
        " for oven in ovens if oven[0] == run[0]"
        " for drum in drums if drum[0] == run[0]"
        " for tube in tubes if tube[0] == run[0]"
        " for bench in benches if bench[0] == run[0]"
        " for slot in slots if slot[0] == run[0])",
        {
            "runs": _copies(-2, 1000000),
            "rolls": _copies(-2, 900000),
            "coats": _copies(-2, 700000),
            "ovens": _copies(-2, 800000),
            "drums": _copies(-2, 1),
            "tubes": _copies(-2, 2),
            "benches": _copies(-2, 3),
            "slots": (),
        },
        0,
    )

    # Quantity and price must stay paired on each sale. The 127 large
    # sales and returns exactly cancel. Two small returns remain.
    correlated = (
        "paired sales and returns",
        "sum(sale[1] * sale[2] * scheme[1] for scheme in schemes"
        " for sale in sales if sale[0] >= scheme[2]"
        " for shop in shops if shop[0] == scheme[0]"
        " for aisle in aisles if aisle[0] == scheme[0]"
        " for kiosk in kiosks if kiosk[0] == scheme[0]"
        " for plan in plans if plan[0] == scheme[0]"
        " for card in cards if card[0] == scheme[0]"
        " for booth in booths if booth[0] == scheme[0])",
        {
            "schemes": ((-9, 1, -3, 0),),
            "sales": (
                ((-3, 500000, 400000, 0),) * 127
                + ((1, -250000, 800000, 0),) * 127
                + ((0, -1, 3, 0),) * 2
            ),
            "shops": _copies(-9, 1),
            "aisles": _copies(-9, 2),
            "kiosks": _copies(-9, 3),
            "plans": _copies(-9, 4),
            "cards": _copies(-9, 5),
            "booths": _copies(-9, 6),
        },
        -6 * 256**6,
    )
    return margin, freight, reversals, thresholds, usable, exclusions, missing, correlated
