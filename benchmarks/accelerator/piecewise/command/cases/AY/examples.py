"""Admission receipts and timed entry for a synthetic festival."""


def cases():
    # Booking numbers 40000 through 160000 are family groups.
    # Both boundary groups win free entry but still rent a guide.
    family = (1, -200000, 40000 * 160000)
    people = ("if", "<=", *family, 4, 2)
    early = ("if", "<", 0, 1, -200, ("+", 1300, "x"), 1500)
    ticket = ("if", "==", *family, 0, early)
    guides = ("if", "<", *family, 2, 1)
    rental = ("if", "==", 0, 1, -100000, 0, 300)
    cents = ("+", ("*", people, ticket), ("*", guides, rental))

    # Sum person-nanoseconds until session end over all possible arrival
    # instants. Only the final two hours admit visitors, in groups of 2 or 4.
    second = ("*", 1000, 1000000)
    start, switch = 992800 * 10**9, 996400 * 10**9
    first = ("*", 2, ("-", ("*", 996400, second), "x"))
    last = ("*", 4, ("-", ("*", 1000000, second), "x"))
    # Both tests include the switch instant. The later session takes priority.
    window = ("if", "<=", 1, -start - switch, start * switch, first, 0)
    time = ("if", ">=", 0, 1, -switch, last, window)
    return (("receipts", 200000, cents), ("attendance", 10**15, time))
