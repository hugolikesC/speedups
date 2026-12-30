from random import Random

TITLE = "Sound effect filenames by catalogue code and take"
DESCRIPTION = (
    "A shuffled WAV catalogue sorts by effect code and take number, preserving "
    "import order for different microphones on the same take."
)
_EFFECTS = (
    "door-latch", "metal-rattle", "paper-fold", "glass-clink",
    "switch-click", "wood-creak", "key-jingle", "water-splash",
)


def make(n, seed):
    rng = Random(seed)
    extra = n // 40
    first = rng.randrange(100000, 900000)
    numbers = list(range(first, first + n - extra))
    rng.shuffle(numbers)
    rows = []
    for i, number in enumerate(numbers):
        code = f"FX{number:06d}"
        stem = f"{code}_{rng.choice(_EFFECTS)}"
        take = rng.randint(1, 8)
        rows.append((code, take, f"{stem}_T{take:02d}_close.wav"))
        if i < extra:
            if i % 2:
                rows.append((code, take, f"{stem}_T{take:02d}_room.wav"))
            else:
                rows.append((code, take + 1, f"{stem}_T{take + 1:02d}_close.wav"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
