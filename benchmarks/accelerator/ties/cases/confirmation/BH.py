import random


TITLE = "Bicycle chainring lots by model and tooth count"
DESCRIPTION = (
    "A distributor sorts shuffled lots of bicycle chainrings by model code "
    "and then by increasing tooth count, keeping matching lots in input order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    model_number = 1
    while len(rows) < n:
        remaining = n - len(rows)
        # Leave at least 16 lots for the next model whenever a split is needed.
        size = remaining if remaining <= 64 else rng.randint(16, min(64, remaining - 16))
        model = f"CR-{model_number:03d}"
        for _ in range(size):
            teeth = rng.randrange(28, 43, 2)
            finish = rng.choice(("black", "silver"))
            quantity = rng.randint(1, 24)
            lot_number = len(rows) + 1
            rows.append((model, teeth, finish, lot_number, quantity))
        model_number += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return max(1, n // 2)
