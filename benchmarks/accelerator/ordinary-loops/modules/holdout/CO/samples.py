"""An early return leaves the rest of the enclosing function in scope."""


def cases():
    prefix = b"# One crate for each loading bay.\n" * 160
    crates = prefix + b"""def crates(n):
    if n < 1:
        return 0

# Count the bays on both sides of each aisle.
    count = 0
    for aisle in range(n):
        count += 2 * (aisle + 1)
    return count

def crates_left(n):
    return n
"""
    fare = b"""currency = "cents"

def fare(n):
    if n <= 1:
        return 0  # First stop is free.
    cost = 0
    for stop in range(1, n):
        cost += 30 if stop < 5 else 15
    return cost

zone = 4
""" + b"# Ordinary weekday service.\n" * 190
    seats = b"""# Seating chart
def seats(rows):
    if rows == 0:
        return 0
    if rows == 1:
        return 12

    count = 12
    for row in range(1, rows):
        count += 12 + 2 * row
    return count"""
    fence = b"""def panels(n):
    return n + 1

def posts(n):
    if n < 2:
        return (
            n + 1
        )

    total = 1
    for row in range(n):
        total += row + 2
    return total

paint = "green"
"""
    labels = b"""# Label numbers
def labels(n, start=1):
    if n <= 0: return 0
    return sum(
        start + i
        for i in range(n)
    )

def labels_used(n):
    return n
"""
    weights = b'''"""A previous weight estimate.

def weight(n):
    if n == 0:
        return 0
    return n * 10
"""

def weight(n):
    if n == 0:
        return 0
    grams = 5
    for box in range(n):
        grams += 8 + box
    return grams
'''
    return (
        (crates, 161, "crates"),
        (fare, 3, "fare"),
        (seats, 2, "seats"),
        (fence, 4, "posts"),
        (labels, 2, "labels"),
        (weights, 9, "weight"),
        (crates, 163, "crates"),
        (fence, 1, "posts"),
        (labels, 2, "labels_used"),
        (weights, 3, "weight"),
    )
