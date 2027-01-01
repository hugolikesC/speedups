"""Count distinct one-letter words in an ASCII stockroom report.

Each of n lines records a bin check. A word is a maximal run of letters
A through Z in either case. For example, "Bins B/c" contributes b and c,
while "Bin BC" contributes neither. The word "a" in a status counts too.
Repeated words count once regardless of case. An empty report scores zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    letters = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", rng.randint(4, 20))
    statuses = ("empty", "low", "restocked", "half full", "awaiting a count")
    lines = []
    for _ in range(n):
        label = rng.choice(letters)
        kind = rng.randrange(6)
        if kind == 0:
            label += rng.choice(letters)
        elif kind == 1:
            label += "/" + rng.choice(letters)
        if rng.randrange(2):
            label = label.lower()
        heading = "Bins" if kind == 1 else "Bin"
        lines.append(f"{heading} {label}: {rng.choice(statuses)}.")
    return ("\n".join(lines),)


def total(report):
    separators = {code: " " for code in range(128) if not chr(code).isalpha()}
    words = report.translate(separators).split()
    return len({word.lower() for word in words if len(word) == 1})


def check(report):
    """Look for each letter with a nonletter on both sides."""
    text = " " + report.upper() + " "
    seen = []
    for i in range(1, len(text) - 1):
        letter = text[i]
        if not "A" <= letter <= "Z":
            continue
        if "A" <= text[i - 1] <= "Z" or "A" <= text[i + 1] <= "Z":
            continue
        if letter not in seen:
            seen.append(letter)
    return len(seen)
