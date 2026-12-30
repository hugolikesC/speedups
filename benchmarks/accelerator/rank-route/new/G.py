import random


TITLE = "Cheese counter packing trays by pickup window"
DESCRIPTION = (
    "Fill a tray of up to twelve orders by earliest pickup window, then by "
    "cheese name so staff can cut consecutive portions from the same block. "
    "Keep matching tickets in arrival order."
)


def make(n, seed):
    rng = random.Random(seed)
    cheeses = ("Brie", "Cheddar", "Comte", "Gouda", "Manchego", "Stilton")
    portions = (100, 150, 200, 250, 300, 400, 500)
    tickets = []
    for number in range(1, n + 1):
        # Half-hour windows from 09:00 through 17:30, in minutes from midnight.
        pickup = 9 * 60 + 30 * rng.randrange(18)
        cheese = rng.choice(cheeses)
        grams = rng.choice(portions)
        tickets.append((pickup, cheese, grams, f"C{number:04d}"))
    return tuple(tickets)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
