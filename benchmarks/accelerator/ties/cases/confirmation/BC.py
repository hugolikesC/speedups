import random


TITLE = "Local camping gear search by pickup time and weight"
DESCRIPTION = "A local rental index ranks camping gear by minutes until pickup and then by packed weight in grams, with most units ready now."

_MODELS = (
    ("Solo tent", 1280),
    ("Dome tent", 2450),
    ("Trail tarp", 540),
    ("Foam mat", 350),
    ("Air mat", 430),
    ("Sleeping bag", 890),
    ("Camp stool", 720),
    ("Folding chair", 1360),
    ("Lantern", 290),
    ("Cook set", 610),
)


def make(n, seed):
    rng = random.Random(seed)
    ready = (3 * n + 4) // 5
    booked = n - ready
    # Some pairs return together. Other units have separate five-minute slots.
    pairs = booked // 16
    slots = rng.sample(range(5, 28 * 24 * 60 + 1, 5), booked - pairs)
    waits = [0] * ready + slots + slots[:pairs]
    rows = []
    for unit, minutes in enumerate(waits, 1):
        model, grams = rng.choice(_MODELS)
        rows.append((unit, model, minutes, grams))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return None
