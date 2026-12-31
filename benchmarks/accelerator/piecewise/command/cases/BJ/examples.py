"""Storage planning for a closing ledger and a large archive."""


def cases():
    # Save a whole ledger after each record. A 56-byte header precedes
    # 72-byte entries. Retain more replicas over the final twelve saves.
    n = 200000
    a, audit, z = n - 12, n - 7, n - 1
    size = ("+", 128, ("*", 72, "x"))
    closing = ("if", "==", 1, -2 * z, z * z, 5, 4)
    checks = ("if", "!=", 1, -2 * audit, audit * audit, 2, 3)
    final = ("if", "==", 1, 1 - 2 * z, z * (z - 1), closing, checks)
    copies = ("if", "<=", 1, -a - z, a * z, final, 1)
    ledger = ("ledger", n, ("*", size, copies))

    # Count all possible record placements in a petabyte. A tag occupies
    # 1, 4 or 8 bytes, followed by any positive payload fitting the file.
    # With r bytes left, a fitting tag of width w allows r-w lengths.
    n = 10**15
    room = ("-", ("*", 1000000, ("*", 1000000, 1000)), "x")
    full = ("-", ("*", 3, room), 13)
    pair = ("-", ("*", 2, room), 5)
    one = ("if", "==", 1, 2 - 2 * n, (n - 1)**2, 0, ("-", room, 1))
    tail = ("if", "<=", 1, 13 - 2 * n, (n - 5) * (n - 8), pair, one)
    count = ("if", ">=", 1, 9 - 2 * n, n * (n - 9), full, tail)
    return ledger, ("archive", n, count)
