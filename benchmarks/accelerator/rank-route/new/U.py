import random


TITLE = "Boardwalk timber cut list by profile and length"
DESCRIPTION = (
    "The workshop groups boardwalk cut tickets alphabetically by stock profile "
    "and lists the longest pieces first within each group. Equal cuts retain "
    "their submission order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Stock profile, usual cut lengths in millimetres and maximum batch size.
    stock = (
        ("Deck 28x145", (1200, 1500, 1800, 2100), 20),
        ("Edging 32x95", (1800, 2400, 3000), 4),
        ("Rail 45x70", (1500, 1800, 2400), 4),
        ("Trim 20x65", (600, 900, 1200, 1500), 8),
    )
    tickets = []
    for number in range(1, n + 1):
        profile, lengths, batch = rng.choice(stock)
        length = rng.choice(lengths)
        if rng.randrange(4) == 0:
            length -= 5 * rng.randint(1, 59)
        quantity = rng.randint(1, batch)
        tickets.append((profile, length, quantity, f"BW-{number:05d}"))
    return tuple(tickets)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return None
