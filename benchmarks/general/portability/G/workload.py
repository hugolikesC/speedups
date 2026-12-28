"""Plan the first eligible departmental handoff for each incoming parcel."""

from random import Random


CART_GRAMS = 15_000
CART_EDGE_MM = 800
LEAD_MINUTES = 15
COLLECT = (0, -1, -1)


def compute(row):
    """Return (method, service-day offset, minute) for a single parcel."""
    grams = row[3]
    if grams > CART_GRAMS:
        return COLLECT
    x, y, z = row[4], row[5], row[6]
    longest = max(x, y, z)
    if longest > CART_EDGE_MM:
        return COLLECT

    # Unsigned parcels can go into the cabinet in any axis-aligned orientation.
    method = 2
    if row[7] == 0 and grams <= row[11] and longest <= row[10]:
        shortest = min(x, y, z)
        middle = x + y + z - shortest - longest
        if shortest <= row[8] and middle <= row[9]:
            method = 1

    first, last = row[12], row[13]
    if method == 2:
        opens, closes = row[14], row[15]
        # If only one stop is staffed, it is both the first and the last.
        if not opens <= first < closes:
            if not opens <= last < closes:
                return COLLECT
            first = last
        elif last >= closes:
            last = first

    ready = row[2] + LEAD_MINUTES
    if ready <= first:
        return method, 0, first
    if ready <= last:
        return method, 0, last
    return method, 1, first


def special(rows, requests):
    """Direct batch implementation for already joined records and empty requests."""
    answers = []
    emit = answers.append
    for (_dept, _item, scan, mass, a, b, c, signed, small, medium, large,
         rating, early, late, opens, closes) in rows:
        if mass > CART_GRAMS or a > CART_EDGE_MM or b > CART_EDGE_MM or c > CART_EDGE_MM:
            emit(COLLECT)
            continue

        cabinet = False
        if not signed and mass <= rating:
            # Order the edges longest first, regardless of parcel orientation.
            if a < b:
                a, b = b, a
            if b < c:
                b, c = c, b
            if a < b:
                a, b = b, a
            cabinet = c <= small and b <= medium and a <= large

        method = 1 if cabinet else 2
        early_ok = cabinet or opens <= early < closes
        late_ok = cabinet or opens <= late < closes
        ready = scan + LEAD_MINUTES
        if early_ok and ready <= early:
            emit((method, 0, early))
        elif late_ok and ready <= late:
            emit((method, 0, late))
        elif early_ok:
            emit((method, 1, early))
        elif late_ok:
            emit((method, 1, late))
        else:
            emit(COLLECT)
    return tuple(answers)


def cases(seed):
    """Create two matched intake streams for the same departmental schedules."""
    draw = Random(seed).random

    def integer(low, high):
        return low + int(draw() * (high - low + 1))

    departments = []
    for _ in range(60):
        opens = 15 * integer(32, 50)
        closes = opens + 15 * integer(12, 28)
        departments.append((
            10 * integer(8, 20), 10 * integer(22, 33), 10 * integer(35, 52),
            1000 * integer(0, 8), 5 * integer(108, 132), 5 * integer(162, 192),
            opens, closes,
        ))

    def box(stock):
        if stock:
            x, y, z = integer(165, 355), integer(105, 255), integer(35, 140)
        else:
            x, y, z = integer(150, 530), integer(85, 350), integer(25, 245)
            if integer(1, 12) == 1:
                x = integer(730, 980)
        # A fixed packaging allowance plus a density in grams per litre.
        mass = 100 + x * y * z * integer(100, 480) // 1_000_000
        return mass, x, y, z

    catalogue = tuple(box(True) for _ in range(5))
    ordinary, adverse = [], []
    scans = sorted(integer(435, 1020) for _ in range(360))
    for serial, minute in enumerate(scans, 1):
        dept = integer(1, 60)
        profile = departments[dept - 1]
        signed = int(integer(1, 6) == 1)
        custom = box(False)
        item, parcel = 1000 + serial, custom
        if integer(1, 5) <= 3:
            item = integer(1, 5)
            parcel = catalogue[item - 1]
        ordinary.append((dept, item, minute, *parcel, signed, *profile))
        adverse.append((dept, 1000 + serial, minute, *custom, signed, *profile))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
