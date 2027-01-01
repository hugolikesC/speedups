"""Look up affected part labels in bills of materials for open bookcases.

Each sheet covers a batch of bays built with the same pin and screw sizes.
A supplier's revision list includes these fittings, door hardware for closed
cabinets and boards from the full finish catalogue. Some queries cover a
whole family of boards while others specify the exact cut in millimetres.
"""

from random import Random


FINISHES = ("ash", "oak", "walnut", "white", "black")
BOARDS = ("TOP", "BASE", "SHELF")
WIDTHS = range(400, 1250, 50)
DEPTHS = range(250, 650, 50)


def _label(board, finish, width, depth):
    return f"{board}-{finish}-{width}x{depth}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    finishes = rng.sample(FINISHES, 4)
    pin = f"PIN-{rng.choice((5, 6, 8))}mm"
    screw = f"SCREW-4x{rng.choice((35, 40, 45, 50))}"
    batch = rng.randint(10000, 90000)
    files = []

    for number in range(count):
        sheet = bytearray(
            f"Open shelving batch {batch + number}   dimensions in mm\n"
            "Bay   Qty   Component label\n", "ascii"
        )
        # Even a short sheet contains the two shared fittings. A long export
        # can include many different widths, depths and shelf counts.
        for bay in range(1, length // 100 + 2):
            finish = rng.choice(finishes)
            width = rng.choice(WIDTHS)
            depth = rng.choice(DEPTHS)
            shelves = rng.randint(2, 7)
            height = 300 * (shelves + 1)
            rows = (
                (8, screw),
                (4 * shelves, pin),
                (2, _label("SIDE", finish, height, depth)),
                (1, _label("TOP", finish, width, depth)),
                (1, _label("BASE", finish, width, depth)),
                (shelves, _label("SHELF", finish, width, depth)),
            )
            for qty, label in rows:
                sheet.extend(f"{bay:04d}  {qty:3d}   {label}\n".encode("ascii"))
            if len(sheet) >= length:
                break
        files.append(bytes(sheet[:length]).ljust(length))

    queries = [pin, screw, "HINGE-35mm", "HANDLE-128mm"]
    groups = [f"{board}-{finish}-" for board in BOARDS for finish in FINISHES]
    queries.extend(rng.sample(groups, min(len(groups), terms // 8)))

    # Sample catalogue positions without constructing every possible label.
    slots = len(groups) * len(WIDTHS) * len(DEPTHS)
    for index in rng.sample(range(slots), terms - len(queries)):
        group, depth = divmod(index, len(DEPTHS))
        group, width = divmod(group, len(WIDTHS))
        queries.append(f"{groups[group]}{WIDTHS[width]}x{DEPTHS[depth]}")
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
