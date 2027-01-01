"""Count filled entries on hand-typed stationery request lines.

Each line lists supplies separated by commas, with no quoting or escaping.
An empty field or one containing only whitespace contributes zero. A
multiword request counts once, and repeated requests count separately.
The result is the number of filled fields across all lines.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    entries = ("tape", "glue", "A4 pad", "red pen", "2 clips", "pins", "ink", "", "", " ")
    lines = []
    for _ in range(n):
        fields = []
        for _ in range(rng.randint(1, 4)):
            left = rng.choice(("", " "))
            right = rng.choice(("", "", "", " "))
            fields.append(left + rng.choice(entries) + right)
        lines.append(",".join(fields) + "\n")
    return ("".join(lines),)


def total(text):
    return sum(
        1
        for line in text.splitlines()
        for field in line.split(",")
        if field.strip()
    )


def check(text):
    """Count the first nonblank character after each field boundary."""
    count = 0
    filled = False
    for char in text:
        if char in ",\r\n\v\f\x1c\x1d\x1e":
            filled = False
        elif not filled and not char.isspace():
            count += 1
            filled = True
    return count
