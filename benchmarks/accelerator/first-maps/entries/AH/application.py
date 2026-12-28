"""Reserve uniform shelf compartments for lots of rotatable cartons."""

from operator import itemgetter


def label():
    return "Carton shelf reservations and loading orientations"


def unique(seed, n):
    # Enumerate a rectangular grid of carton sizes and order quantities.
    # Both strides are coprime to the grid size, whose prime factors are 2 and 5.
    size = 160 * 128 * 80 * 800
    tickets = []
    for i in range(n):
        index = (seed * 37_452_613 + i * 539_813_371) % size
        box, quantity = divmod(index, 800)
        pair, z = divmod(box, 80)
        x, y = divmod(pair, 128)
        a, b, c = 100 + 5 * x, 80 + 5 * y, 40 + 5 * z
        tickets.append(((a * 1000 + b) * 1000 + c) * 1000 + quantity + 1)
    return tuple(tickets)


def convert(item):
    """Return ten times the compartment count plus the pose, or zero if oversize."""
    box, quantity = divmod(item, 1000)
    pair, c = divmod(box, 1000)
    a, b = divmod(pair, 1000)
    poses = ((a, b, c), (b, a, c), (a, c, b),
             (c, a, b), (b, c, a), (c, b, a))
    best = 0
    for pose, (width, depth, height) in enumerate(poses, 1):
        capacity = (1200 // width) * (600 // depth) * (400 // height)
        if capacity > best:
            best, choice = capacity, pose
    if not best:
        return 0
    return 10 * ((quantity + best - 1) // best) + choice


def fast(items):
    """Share all six capacity calculations between equivalent carton sizes."""
    answers = dict.fromkeys(items)
    layouts = {}
    for ticket in answers:
        box, quantity = divmod(ticket, 1000)
        pair, c = divmod(box, 1000)
        a, b = divmod(pair, 1000)
        profile = (1200 // a, 1200 // b, 1200 // c)
        layout = layouts.get(profile)
        if layout is None:
            x, y, z = profile
            # Counts along the 600 and 400 mm axes follow from the 1200 mm count.
            xd, yd, zd = x // 2, y // 2, z // 2
            xh, yh, zh = x // 3, y // 3, z // 3
            capacities = (x * yd * zh, y * xd * zh, x * zd * yh,
                          z * xd * yh, y * zd * xh, z * yd * xh)
            best = max(capacities)
            layout = best, capacities.index(best) + 1
            layouts[profile] = layout
        capacity, pose = layout
        answers[ticket] = 10 * (1 + (quantity - 1) // capacity) + pose if capacity else 0

    if len(answers) == len(items):
        return tuple(answers.values())
    # A duplicate implies at least two positions, so itemgetter returns a tuple.
    return itemgetter(*items)(answers)
