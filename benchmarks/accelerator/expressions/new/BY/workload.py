"""Audit the mass of alternative double-box packing plans for ceramics."""


def _cube(side):
    return "*", side, ("*", side, side)


def _saving():
    item, old = ("col", 0, 1), ("col", 0, 3)
    inner, exterior, carton_g = ("col", 1, 0), ("col", 1, 1), ("col", 1, 3)
    outer, shipper_g, tape_cm, tape_g_m = (("col", 2, j) for j in range(4))
    primary, secondary, liner_g = (("col", 3, j) for j in (1, 2, 3))

    tare = ("+", ("+", carton_g, shipper_g), liner_g)
    allowance = ("*", 1000, ("-", old, tare))
    first_fill = ("*", primary, ("-", _cube(inner), _cube(item)))
    second_fill = ("*", secondary, ("-", _cube(outer), _cube(exterior)))
    tape = ("*", 10, ("*", tape_cm, tape_g_m))
    return "-", allowance, ("+", tape, ("+", first_fill, second_fill))


def generate(seed, n):
    """Return the four source tables, fit conditions, profile field and formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")

    # A fixed integer recurrence makes the same seed portable across runtimes.
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    profiles = min(4, (n + 3) // 4)
    pieces = []
    for _ in range(n):
        profile = 1 + draw(profiles)
        side = 8 + 2 * draw(7) + 2 * (profile // 2)
        clearance = side + 2 * (profile + 1)
        previous_g = 550 + 2 * side * side + 200 * profile + draw(500)
        pieces.append((profile, side, clearance, previous_g))

    # Each stock list includes a large general-purpose size. Board mass
    # estimates include flaps and round up from grams per square metre.
    cartons = []
    for i in range((n + 1) // 2):
        inside = 36 if i == 0 else 12 + 2 * draw(13)
        outside = inside + 2
        required = outside + 2 * (2 + draw(2))
        board = 450 + 25 * draw(7)
        grams = (8 * outside * outside * board + 9999) // 10000
        cartons.append((inside, outside, required, grams))

    shippers = []
    for i in range((n + 2) // 3):
        inside = 46 if i == 0 else 20 + 2 * draw(14)
        board = 600 + 25 * draw(9)
        grams = (8 * (inside + 2)**2 * board + 9999) // 10000
        tape_cm = 6 * (inside + 2) + 40
        shippers.append((inside, grams, tape_cm, 3 + draw(4)))

    kits = []
    for i in range((n + 3) // 4):
        profile = 1 + i % profiles
        primary = 15 + 4 * profile + draw(11)
        secondary = 8 + 2 * profile + draw(9)
        liner_g = 5 + 7 * profile + draw(7)
        kits.append((profile, primary, secondary, liner_g))

    tables = (tuple(pieces), tuple(cartons), tuple(shippers), tuple(kits))
    edges = ((0, 2, "<=", 0), (1, 2, "<=", 0), (0, 0, "==", 0))
    return tables, edges, 0, _saving()
