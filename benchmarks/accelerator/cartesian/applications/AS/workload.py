"""Cost scenarios for rectangular padded table linens."""

from random import Random


def _order(rng):
    # Finished width and length, seam allowance per edge, number of pieces.
    style = rng.randrange(10)
    if style < 3:
        side = rng.randrange(90, 126, 5)
        return side, side, rng.choice((6, 8)), rng.choice((4, 6, 8, 12))
    if style < 8:
        width = rng.randrange(280, 361, 10)
        length = width + rng.randrange(100, 161, 10)
        return width, length, rng.choice((8, 10, 12)), rng.choice((2, 4, 6, 8, 12))
    width = rng.randrange(300, 451, 10)
    length = rng.randrange(1000, 2001, 50)
    return width, length, 12, rng.choice((1, 2))


def _cloth(rng, print_chance):
    # Cents per square metre, extra trim per side on each axis, setup cents.
    if rng.randrange(5) < print_chance:
        across = rng.choice((4, 8, 12, 20, 30))
        along = rng.choice((0, across, 2 * across))
        rate = rng.randint(1000, 2200) + 5 * (across + along)
        return rate, across, along, rng.randint(75, 300)
    return rng.randint(550, 1250), 0, 0, rng.choice((0, 25, 50, 75))


def _padding(rng):
    # Thicker batting needs extra clearance and more handling.
    thickness = rng.choice((1, 2, 2, 3, 4, 6))
    rate = 180 + thickness * 95 + rng.randint(0, 100)
    inset = thickness + rng.randint(1, 3)
    stitching = 40 + thickness * 8 + rng.randint(0, 15)
    cutting = 8 + thickness * 3 + rng.randint(0, 5)
    return rate, inset, stitching, cutting


def _columns(i):
    return tuple(("col", i, k) for k in range(4))


def _formula():
    width, length, seam, quantity = _columns(0)

    def sheet(i):
        rate, across, along, setup = _columns(i)
        w = ("+", width, ("*", 2, ("+", seam, across)))
        h = ("+", length, ("*", 2, ("+", seam, along)))
        return ("*", rate, ("*", w, h)), setup

    face, face_fee = sheet(1)
    back, back_fee = sheet(2)
    rate, inset, stitching, cutting = _columns(3)
    w = ("-", width, ("*", 2, inset))
    h = ("-", length, ("*", 2, inset))
    fill = ("*", rate, ("*", w, h))

    # Square millimetres times cents per square metre give millionths of a cent.
    materials = ("+", ("+", face, back), fill)
    sewing = ("*", 2000, ("*", stitching, ("+", width, length)))
    labor = ("+", sewing, ("*", 1_000_000, cutting))
    setup = ("*", 1_000_000, ("+", face_fee, back_fee))
    return ("+", ("*", quantity, ("+", materials, labor)), setup)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer order count from 1 through 8192")
    rng = Random(seed)
    orders = tuple(_order(rng) for _ in range(n))
    faces = tuple(_cloth(rng, 4) for _ in range((n + 1) // 2))
    backs = tuple(_cloth(rng, 1) for _ in range((n + 2) // 3))
    padding = tuple(_padding(rng) for _ in range((n + 7) // 8))
    return (orders, faces, backs, padding), _formula()
