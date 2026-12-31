"""Quote matching screw covers across two compatible hardware catalogues."""

SOURCE = "sum(2 * screw[3] + bracket[1] * bracket[2] * (bracket[3] + screw[1] + 2 * screw[2]) for bracket in brackets for screw in fasteners if screw[0] != bracket[0])"


def direct(data):
    brackets = data["brackets"]
    fasteners = data["fasteners"]
    return sum(2 * screw[3] + bracket[1] * bracket[2] * (bracket[3] + screw[1] + 2 * screw[2]) for bracket in brackets for screw in fasteners if screw[0] != bracket[0])


def generate(seed, n):
    """List two finish variants per product family, ending at exactly n offers."""
    # A fixed integer recurrence makes the catalogue independent of the
    # interpreter's random selection routines and dictionary ordering.
    stream = (seed * 104729 + 65537) % 2147483646 + 1

    def pick(size):
        nonlocal stream
        stream = stream * 48271 % 2147483647
        return stream * size // 2147483647

    # Black, white, zinc, nickel, bronze, brass and grey. Repeated options
    # reflect how often suppliers carry the popular combinations.
    paint = ((0, 1), (0, 1), (0, 1), (0, 2), (0, 3), (0, 4), (1, 6), (2, 3), (4, 5))
    plating = ((0, 2), (0, 2), (0, 2), (1, 2), (1, 2), (0, 1), (2, 3), (3, 5), (4, 6))
    cover_cents = (7, 8, 9, 13, 16, 18, 10)
    # Ring price, fitting seconds and setup seconds for each screw head style.
    heads = ((3, 6, 25), (5, 8, 35), (7, 11, 40), (9, 14, 60))
    brackets, fasteners = [], []
    for _ in range(0, n, 2):
        paint_pair = paint[pick(len(paint))]
        plate_pair = plating[pick(len(plating))]
        quantity = (1 + pick(8)) * (2 + pick(2))
        holes = 2 + pick(3)
        premium = pick(5)
        ring, seconds, setup = heads[pick(len(heads))]
        ring += pick(3)
        seconds += pick(4)
        setup += pick(11)
        left, right = pick(2), pick(2)
        for variant in range(2):
            color = paint_pair[left ^ variant]
            finish = plate_pair[right ^ variant]
            brackets.append((color, quantity, holes, cover_cents[color] + premium))
            fasteners.append((finish, ring, seconds, setup))
            if len(brackets) == n:
                break
    return {"brackets": tuple(brackets), "fasteners": tuple(fasteners)}
