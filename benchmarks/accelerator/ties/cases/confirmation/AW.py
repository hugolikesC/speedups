import random


TITLE = "Door-to-door furniture dispatch by release time and route"
DESCRIPTION = (
    "Most furniture orders are ready at opening, and dispatch sorts stops by "
    "release time and then by route code, ignoring case and extra spaces."
)


def make(n, seed):
    rng = random.Random(seed)
    later = 2 * n // 5
    # Some incoming pallets release a pair of orders together.
    pairs = later // 12
    arrivals = rng.sample(range(1, 8 * 3600 + 1), later - pairs)
    arrivals.extend(rng.sample(arrivals, pairs))
    releases = [0] * (n - later) + arrivals

    rows = []
    for ticket, released in enumerate(releases, 1):
        area = rng.choice(("North", "South", "East", "West"))
        route = rng.randint(1, 12)
        # The two booking feeds print the same route codes differently.
        if rng.randrange(2):
            label = f" {area.upper()}  {route:02d} "
        else:
            label = f"{area} {route:02d}"
        piece = rng.choice(("sofa", "desk", "wardrobe", "bookcase", "bed frame"))
        rows.append((released, label, ticket, piece))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return max(1, n // 10)
