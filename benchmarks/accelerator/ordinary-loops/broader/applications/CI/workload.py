"""Count stockroom notes that mention a supply by its exact name.

The input is ASCII text with one note per line, separated by newlines.
Match the literal phrase case-sensitively, including any internal spaces.
A letter, digit or underscore immediately outside either end disqualifies
a match. Each line counts at most once. An empty phrase matches nothing.
"""

from random import Random


_SUPPLIES = ("clip", "label", "pen", "pad", "ink pad", "zip tie", "A4 sheet", "file")
_NOTES = (
    "{item}",
    "pick {item} x{qty}",
    "{item} and {other}",
    "order {qty} {item}s",
    "bin {qty} ({item})",
    "SKU {item}_{qty}",
    "out of {item}s - try {other}",
    "pack {item}, spare {item}",
    "{item}-kit",
    "check {other} / {item}",
)
_WORD = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def generate(seed, n):
    rng = Random(seed)
    phrase = rng.choice(_SUPPLIES)
    lines = []
    for _ in range(n):
        template = rng.choice(_NOTES)
        lines.append(
            template.format(
                item=rng.choice(_SUPPLIES),
                other=rng.choice(_SUPPLIES),
                qty=rng.randint(2, 50),
            )
        )
    return "\n".join(lines), phrase


def total(text, phrase):
    if not phrase:
        return 0
    count = 0
    for line in text.split("\n"):
        start = line.find(phrase)
        while start != -1:
            end = start + len(phrase)
            left_ok = start == 0 or line[start - 1] not in _WORD
            right_ok = end == len(line) or line[end] not in _WORD
            if left_ok and right_ok:
                count += 1
                break
            start = line.find(phrase, start + 1)
    return count


def check(text, phrase):
    if not phrase:
        return 0
    count = 0
    for line in text.split("\n"):
        padded = " " + line + " "
        for i in range(1, len(line) - len(phrase) + 2):
            j = i + len(phrase)
            if padded[i:j] != phrase:
                continue
            edges = padded[i - 1] + padded[j]
            if not any(c.isalnum() or c == "_" for c in edges):
                count += 1
                break
    return count
