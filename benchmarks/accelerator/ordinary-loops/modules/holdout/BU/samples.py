"""Check adjacent definitions and the last line of a file without a line feed."""


def cases():
    seats = b"""def seats(n):
    places = 0
    for row in range(n):
        places += 6 + row
    return places
def seats_reserved(n):
    blocked = 0
    for row in range(n):
        blocked += 2
    return blocked  # aisle seats"""

    postage = b"# Rates are given in whole cents.\n" * 160 + b"""def letter(n):
    cents = 0
    for i in range(n):
        cents += 3 + i
    return cents
def parcel(n):
    cents = 0
    for i in range(n):
        cents += 8 + 2 * i
    return cents"""

    labels = (
        b"""def labels(n):
    needed = 0
    for box in range(n):
        needed += (box + 1) * 3
    return needed  # three faces
def boxes(n):
    return n + 1
"""
        + b"# Allow a spare box in each shipment.\n" * 140
        + b'UNIT = "boxes"'
    )

    ribbon = b"""# Lengths in centimetres
def border(n):
    return 4 * n
def strips(n):
    length = 0
    for i in range(n):
        length += (
            2 * i
            + 5
        )
    return length""".replace(b"\n", b"\r\n")

    rise = b"""# Total ascent in millimetres
def ascent(n):
    height = 0
    for step in range(n):
        if step < 3:
            height += 120
        else:
            height += 160
    return height"""

    example = b'''"""Examples for a single round
def bonus(n):
    return 2 * n
def points(n):
    return n + 3
"""
def points(n):
    score = 0
    for turn in range(n):
        score += turn + 3
    return score'''

    repeats = b"""def area(n):
    result = 0
    for side in range(n):
        result += side * side
    return result
def area(n):
    result = 0
    for side in range(n):
        result += (side + 1) * (side + 1)
    return result"""

    return (
        (seats, 1, "seats"),
        (seats, 6, "seats_reserved"),
        (seats, 6, "seats"),
        (postage, 166, "parcel"),
        (postage, 165, "parcel"),
        (labels, 1, "labels"),
        (ribbon, 4, "strips"),
        (rise, 2, "ascent"),
        (example, 4, "points"),
        (repeats, 6, "area"),
    )
