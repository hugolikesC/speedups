"""Budget for a graduated set of printed exhibition stands."""

from random import Random


def generate(seed, n):
    """Select dimensions, floor layout and a supplier quote in cents."""
    rng = Random(seed)
    width = rng.randint(8, 12)
    height = rng.randint(13, 19)
    wall_count = (n * rng.randint(4, 7) + 9) // 10
    limit = rng.choice((300, 400, 500, 600))

    one_face = rng.randint(4, 9)
    both_faces = one_face + rng.randint(3, one_face)
    standard = 100 * rng.randint(32, 56)
    reinforced = standard + 100 * rng.randint(13, 22)
    proof = 100 * rng.randint(35, 75)

    # Dimensions are in units of five centimetres. Each unit of area
    # therefore represents one 25 square centimetre printing tile.
    area = ("*", ("+", width, "x"), ("+", height, "x"))
    rate = ("if", ">=", 0, 1, -wall_count, both_faces, one_face)
    frame = ("if", ">", 1, width + height, width * height - limit, reinforced, standard)
    setup = ("if", "==", 0, 1, 0, proof, 0)
    return n, ("+", ("*", area, rate), ("+", frame, setup))


def direct(n, expr):
    """Cost each panel and frame, adding the proof once for a nonempty job."""
    _, printing, fixed = expr
    _, area, rate = printing
    _, frame, setup = fixed
    width, height = area[1][1], area[2][1]
    limit = width * height - frame[4]
    wall_count = -rate[4]
    both_faces, one_face = rate[5], rate[6]
    reinforced, standard = frame[5], frame[6]

    total = setup[5] if n else 0
    for x in range(n):
        tiles = (width + x) * (height + x)
        total += tiles * (one_face if x < wall_count else both_faces)
        total += reinforced if tiles > limit else standard
    return total
