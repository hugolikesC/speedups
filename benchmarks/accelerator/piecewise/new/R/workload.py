"""Labour seconds for a run of aluminium display frames of equal perimeter."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    short = rng.randint(24, 48)
    corners = rng.randint(140, 210)
    seal_rate = rng.randint(1, 3)
    light = rng.randint(35, 55)
    heavy = rng.randint(80, 110)
    hanger = rng.randint(20, 35)
    stay = rng.randint(45, 60)
    saved = rng.randint(8, 18)

    last = n - 1
    width = ("+", short, "x")
    assembly = ("+", corners, ("*", seal_rate, width))
    # The opening is (short + x) by (short + last - x) centimetres.
    fitting = ("if", ">=", -1, last, short * (short + last) - 6400, heavy, light)
    portrait = ("if", ">", 0, -3, last - short, stay, 0)
    hardware = ("if", ">", 0, 3, -short - 2 * last, hanger, portrait)
    same_stop = ("if", "==", 0, 2, -last, -saved, 0)
    return n, ("+", ("+", assembly, fitting), ("+", hardware, same_stop))


def direct(n, expr):
    """Use physical rail lengths to cost each frame in the generated family."""
    _, (_, assembly, fitting), (_, hardware, same_stop) = expr
    _, corners, (_, seal_rate, (_, short, _)) = assembly
    _, _, _, _, offset, heavy, light = fitting
    hanger, portrait = hardware[5:]
    stay = portrait[5]
    credit = same_stop[5]
    longest = short + n - 1
    side_sum = short + longest
    area_limit = short * longest - offset

    total = 0
    for width in range(short, longest + 1):
        height = side_sum - width
        seconds = corners + seal_rate * width
        seconds += heavy if width * height >= area_limit else light
        if width > 2 * height:
            seconds += hanger
        elif height > 2 * width:
            seconds += stay
        elif width == height:
            seconds += credit
        total += seconds
    return total
