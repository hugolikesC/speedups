"""One request per seed packet, recorded in arrival order."""
import random

TITLE = "Seed library packing list for a 24-slot tray"
DESCRIPTION = (
    "Fill a tray with up to 24 seed packets, one per request, starting with "
    "the earliest pickup day. Within each day, visit drawers in shelf order "
    "and fill requests for the same drawer in arrival order."
)


def make(n, seed):
    rng = random.Random(seed)
    stock = (
        ("A01", "Bush bean"), ("A01", "Climbing bean"),
        ("A02", "Snow pea"), ("A02", "Snap pea"),
        ("B01", "Carrot"), ("B01", "Parsnip"),
        ("B02", "Radish"), ("B02", "Turnip"),
        ("C01", "Leaf lettuce"), ("C01", "Romaine lettuce"),
        ("C02", "Spinach"), ("C02", "Chard"),
        ("D01", "Dill"), ("D01", "Parsley"),
        ("D02", "Sweet basil"), ("D02", "Lemon basil"),
    )
    requests = []
    for number in range(1, n + 1):
        day = rng.randint(1, 5)
        drawer, crop = rng.choice(stock)
        requests.append((day, drawer, crop, f"R{number:04d}"))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 24)
