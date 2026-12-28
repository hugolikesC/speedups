"""Home-team points from fixed-width league result records."""

WIDTH = 23


def label():
    return "Home points for a league standings board"


def unique(seed, n):
    """Generate a partial schedule of two-leg, sixteen-club divisions."""
    records = []
    for index in range(n):
        division, fixture = divmod(index, 240)
        week, slot = divmod(fixture, 8)
        leg, pivot = divmod(week, 15)

        # Club 16 stays fixed while the other fifteen rotate.
        home = 15 if slot == 0 else (pivot + slot) % 15
        away = (pivot - slot) % 15
        if (pivot + slot + leg) % 2:
            home, away = away, home
        first = 16 * division + 1
        home += first
        away += first
        result = "HHHDDAA"[(seed + week + home * away + home) % 7]
        records.append(f"{seed:010d} {week + 1:02d} {home:03d}-{away:03d} {result}")
    return tuple(records)


def convert(item):
    result = item[-1]
    if result == "H":
        return 3
    return 1 if result == "D" else 0


def fast(items):
    if len(items) <= 8:
        return tuple(map(convert, items))
    results = "".join(items)[WIDTH - 1::WIDTH]
    points = bytes.maketrans(b"HDA", b"\x03\x01\x00")
    return tuple(results.encode("ascii").translate(points))
