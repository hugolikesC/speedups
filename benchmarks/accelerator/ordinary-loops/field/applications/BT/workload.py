"""Proofread a file of short stage crew instructions for doubled words.

Return the first one-based line number with two consecutive tokens alike
ignoring case, or -1 if there is none. Lines in the ASCII text end at LF.
Blank lines count. Tokens are separated by whitespace within each line,
and punctuation stays attached. A pair cannot straddle a line break.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    actions = ("Move", "Send", "Take", "Roll")
    colours = ("red", "blue", "grey", "gold", "pink")
    items = ("case", "cart", "rack", "drum")
    places = ("dock", "hall", "bay", "gate", "lift")
    lines = []
    for _ in range(n):
        kind = rng.randrange(16)
        if kind == 0:
            lines.append("")
        elif kind == 1:
            lines.append(rng.choice(places).upper())
        else:
            words = [rng.choice(actions), rng.choice(colours), rng.choice(items),
                     "to", rng.choice(places)]
            # Allow roughly one accidental duplication per large file.
            if rng.randrange(max(4, n)) == 0:
                index = rng.randrange(len(words))
                copy = words[index]
                words.insert(index + 1, copy.upper() if rng.randrange(2) else copy)
            separator = rng.choice((" ", " ", " ", " ", "  ", "\t"))
            lines.append(separator.join(words))
    return ("\n".join(lines) + ("\n" if lines else ""),)


def total(text):
    for number, line in enumerate(text.split("\n"), 1):
        for left, right in pairwise(line.lower().split()):
            if left == right:
                return number
    return -1


def check(text):
    # Read one character at a time, flushing an unterminated final token.
    number = 1
    previous = None
    token = ""
    for char in text + "\n":
        if not char.isspace():
            token += char.upper()
            continue
        if token:
            if token == previous:
                return number
            previous = token
            token = ""
        if char == "\n":
            previous = None
            number += 1
    return -1
