"""Two successive charges in cents under three flat-rate schedules."""


def cases():
    # Canoe hire costs 1300 for the first hour and 450 for the next.
    canoe = ("if", "<", 0, 1, -1, 1300, 450)

    # The second pickup alone has four crates. The per-crate rate falls.
    # One at 850 costs 850. Four at 275 cost 1100.
    crates = ("*", ("if", "==", 1, -2, 1, 4, 1),
                   ("if", ">", 0, -1, 1, 850, 275))

    # Both opening days qualify for reduced stall rent at the two roots.
    # Day zero costs 650 and day one costs 525 after a further credit.
    stall = ("if", "<=", 1, -1, 0, ("+", 650, ("*", -125, "x")), 1000)

    return (("canoe", canoe, 1750),
            ("crates", crates, 1950),
            ("stall", stall, 1175))
