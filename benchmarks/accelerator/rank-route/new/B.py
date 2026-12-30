import random


TITLE = "Packing tool chests at a repair cafe"
DESCRIPTION = (
    "Volunteers repack all returned tools in chest number order, placing the "
    "heaviest tools at the bottom of each chest. Tools of equal mass in the "
    "same chest keep their check-in order."
)

# Inventory weights in grams, rounded to the nearest ten.
_TOOLS = (
    ("rubber mallet", 590), ("claw hammer", 480),
    ("adjustable wrench", 310), ("locking pliers", 350),
    ("combination pliers", 220), ("hex key set", 220),
    ("long nose pliers", 160), ("side cutters", 170),
    ("tape measure", 180), ("wire stripper", 160),
    ("ratchet driver", 120), ("spirit level", 150),
    ("precision driver set", 90), ("inspection mirror", 60),
    ("round file", 80), ("utility knife", 90),
)


def make(n, seed):
    rng = random.Random(seed)
    chest = 1
    tag = rng.randrange(10000, 90000)
    rows = []
    while len(rows) < n:
        count = min(n - len(rows), rng.randint(8, 14))
        for tool, grams in rng.sample(_TOOLS, count):
            rows.append((chest, tool, grams, f"TC-{tag}"))
            tag += 1
        chest += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -row[2]


def limit(n):
    return None
