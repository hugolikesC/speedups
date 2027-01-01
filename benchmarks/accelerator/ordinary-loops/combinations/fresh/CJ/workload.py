"""Count fastener orders that start and end with the same product code.

Each line records one order in scan order, with spaces between codes.
Codes are case sensitive. An order with one item counts, and blank lines
are ignored. The answer counts orders, regardless of their item counts.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    catalog = ("B4", "B6", "B6L", "B8", "B10", "N4", "N6", "N8", "W6", "W8")
    lines = []
    for _ in range(n):
        items = rng.choices(catalog, k=rng.randint(1, 7))
        separator = rng.choice((" ", " ", "  "))
        lines.append(separator.join(items))
    return ("\n".join(lines),)


def total(text):
    matches = 0
    for line in text.splitlines():
        items = line.split()
        if items and items[0] == items[-1]:
            matches += 1
    return matches


def check(text):
    # Read from opposite ends without splitting out the middle items.
    matches = 0
    for line in text.split("\n"):
        order = line.strip()
        if order:
            first = order.partition(" ")[0]
            last = order.rpartition(" ")[2]
            matches += first == last
    return matches
