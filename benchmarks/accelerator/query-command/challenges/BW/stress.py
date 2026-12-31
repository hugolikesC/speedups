"""Eight-component notebook inventory calculations with exact integer answers."""


def _stock(*lots):
    names = ("papers", "boards", "coils", "covers", "tabs", "bands", "labels", "cartons")
    return dict(zip(names, lots, strict=True))


def cases():
    million = 1000000
    one = ((1, million, 900000, 210),)
    pair = one * 2

    # Three doubled lots and 256 carton lots give 2048 choices of rows.
    all_lots = (
        "bulk stock",
        "sum(paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "for paper in papers for board in boards for coil in coils for cover in covers "
        "for tab in tabs for band in bands for label in labels for carton in cartons)",
        _stock(pair, pair, pair, one, one, one, one, one * 256),
        2048 * million**8,
    )

    # One decrease and five increases of one unit. The final two components
    # use current stock. Distribution would expose 64 much larger products.
    gain = ((1, 1000000, 999999, 210),) * 2
    loss = ((1, 999999, 1000000, 210),) * 2
    interaction = (
        "six stock changes",
        "sum((paper[1] - paper[2]) * (board[1] - board[2]) * (coil[1] - coil[2]) "
        "* (cover[1] - cover[2]) * (tab[1] - tab[2]) * (band[1] - band[2]) * label[1] * carton[1] "
        "for paper in papers for board in boards for coil in coils for cover in covers "
        "for tab in tabs for band in bands for label in labels for carton in cartons)",
        _stock(loss, gain, gain, gain, gain, gain, pair, pair),
        -256 * million**2,
    )

    # The aggregate change in paper is -256. Six components each have
    # 256 available units and the carton lots together have 128.
    reduced = ((11, 999872, 1000000, 210),) * 2
    standard = ((11, 128, 120, 210),) * 2
    packing = ((11, 64, 60, 210),) * 2
    minimum = (
        "paper loss at minimum",
        "sum((paper[1] - paper[2]) * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "for paper in papers for board in boards if board[0] == paper[0] "
        "for coil in coils if coil[0] == board[0] for cover in covers if cover[0] == coil[0] "
        "for tab in tabs if tab[0] == cover[0] for band in bands if band[0] == tab[0] "
        "for label in labels if label[0] == band[0] for carton in cartons if carton[0] == label[0])",
        _stock(reduced, standard, standard, standard, standard, standard, standard, packing),
        -(2**63),
    )

    # Exactly one combination meets all fit rules. Its current product
    # is 128 * 256^7. Its previous product is one.
    maximum = (
        "growth at maximum",
        "sum(paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "- paper[2] * board[2] * coil[2] * cover[2] * tab[2] * band[2] * label[2] * carton[2] "
        "for paper in papers for board in boards if board[0] == paper[0] "
        "for coil in coils if coil[3] > board[3] for cover in covers if cover[3] >= coil[3] "
        "for tab in tabs if tab[0] == paper[0] for band in bands if band[3] < cover[3] "
        "for label in labels if label[0] == tab[0] for carton in cartons if carton[3] >= cover[3])",
        _stock(
            ((8, 128, 1, 210),),
            ((5, million, 1, 210), (8, 256, 1, 210)),
            ((8, million, 1, 210), (8, 256, 1, 211)),
            ((8, 256, 1, 211), (8, million, 1, 210)),
            ((8, 256, 1, 208), (9, million, 1, 208)),
            ((8, million, 1, 211), (8, 256, 1, 209)),
            ((8, 256, 1, 209), (10, million, 1, 209)),
            ((8, 256, 1, 211), (8, million, 1, 210)),
        ),
        2**63 - 1,
    )

    # The total carton change is zero. Excluding the matching family
    # therefore negates that family's change. Families 1 and 2 contribute
    # opposite amounts, each with two lots in a different component.
    families = ((1, million, 0, 210), (2, million, 0, 210), (3, 1, 0, 210))
    changes = ((1, million, 0, 220), (2, 0, million, 220), (3, 7, 0, 220), (4, 0, 7, 220))
    alternatives = (
        "alternative cartons",
        "sum(paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * (carton[1] - carton[2]) "
        "for paper in papers for board in boards if board[0] == paper[0] "
        "for coil in coils if coil[0] == paper[0] for cover in covers if cover[0] == paper[0] "
        "for tab in tabs if tab[0] == paper[0] for band in bands if band[0] == paper[0] "
        "for label in labels if label[0] == paper[0] for carton in cartons if carton[0] != paper[0])",
        _stock(families + families[:1], families + families[1:2], families, families,
               families, families, families, changes),
        -7,
    )

    missing = (
        "no cartons available",
        "sum(paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "for paper in papers for board in boards for coil in coils for cover in covers "
        "for tab in tabs for band in bands for label in labels for carton in cartons if carton[0] == cover[0])",
        _stock(pair, pair, pair, pair, pair, pair, pair, ()),
        0,
    )

    # Four clearances must be positive and three components can fit flush.
    # This leaves one choice at each strict test and two at each inclusive one.
    sized = ((1, million, 0, 210), (1, million, 0, 211), (1, million, 0, 209))
    closed = ((1, 0, million, 210),)
    clearance = (
        "flush and strict fits",
        "sum((carton[1] - carton[2]) * paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] "
        "for carton in cartons for paper in papers if paper[3] < carton[3] "
        "for board in boards if carton[3] >= board[3] for coil in coils if coil[3] < carton[3] "
        "for cover in covers if cover[3] <= carton[3] for tab in tabs if tab[3] < carton[3] "
        "for band in bands if band[3] <= carton[3] for label in labels if carton[3] > label[3])",
        _stock(sized, sized, sized, sized, sized, sized, sized, closed),
        -8 * million**8,
    )

    # Each revision changes the product by plus or minus a million to
    # the seventh power. Squaring makes both directions contribute.
    steady = ((2, million, million, 210),) * 2
    revised = ((2, million, 999999, 210), (2, 999999, million, 210))
    squared = (
        "squared changes",
        "sum((paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "- paper[2] * board[2] * coil[2] * cover[2] * tab[2] * band[2] * label[2] * carton[2]) "
        "* (paper[1] * board[1] * coil[1] * cover[1] * tab[1] * band[1] * label[1] * carton[1] "
        "- paper[2] * board[2] * coil[2] * cover[2] * tab[2] * band[2] * label[2] * carton[2]) "
        "for paper in papers for board in boards for coil in coils for cover in covers "
        "for tab in tabs for band in bands for label in labels for carton in cartons)",
        _stock(steady, steady, steady, revised, steady, steady, steady, steady),
        256 * million**14,
    )

    return all_lots, interaction, minimum, maximum, alternatives, missing, clearance, squared
