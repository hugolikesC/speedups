"""Incoming bags of spare carriage fittings at a fictional railway museum."""

import random

TITLE = "Railway museum carriage spares in cabinet order"
DESCRIPTION = (
    "The railway museum needs a put-away list for bags of spare carriage fittings. "
    "Visit cabinets in numerical order and drawers alphabetically within each cabinet, "
    "keeping bags for the same drawer in arrival order."
)


def make(n, seed):
    rng = random.Random(seed)
    drawers = (
        ("Latch plate", "Hinge pin", "Door pull", "Keyhole cover"),
        ("Sash lift", "Window catch", "Blind hook", "Curtain ring"),
        ("Seat bracket", "Armrest cap", "Cushion clip", "Footrest hinge"),
        ("Lamp collar", "Shade clip", "Globe ring", "Reflector screw"),
        ("Rack bracket", "Coat hook", "Net clip", "Rail socket"),
        ("Notice frame", "Door numeral", "Label holder", "Seat number plate"),
    )
    bags = []
    for tag in range(1, n + 1):
        cabinet = rng.randrange(1, len(drawers) + 1)
        label = rng.choice(drawers[cabinet - 1])
        quantity = rng.choice((1, 1, 1, 2, 2, 4, 6))
        bags.append((cabinet, label, quantity, f"Bag-{tag:04d}"))
    return tuple(bags)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
