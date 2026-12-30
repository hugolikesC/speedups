import random


TITLE = "Oboe reed trial tray by response grade and pitch"
DESCRIPTION = (
    "A workshop selects up to six oboe reeds for a trial tray, taking response "
    "grades A, B and C in that order. Within each grade, smaller absolute "
    "pitch deviations in cents come first, with ties kept in test order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for number in range(1, n + 1):
        grade = rng.choice(("A", "A", "B", "B", "B", "C"))
        # Signed deviations cluster near the target pitch.
        cents = rng.randint(-10, 10) + rng.randint(-10, 10)
        rows.append((grade, cents, f"R{number:05d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return abs(row[1])


def limit(n):
    return min(n, 6)
