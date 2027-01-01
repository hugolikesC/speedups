"""Count a two-letter sequence in one ASCII line of crowd cheers.

The line has n characters, including spaces and punctuation. Count starting
positions regardless of case, so 'GoOo!' contains two matches for 'oo'.
A line shorter than two characters has no matches.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pair = rng.choice(("Oo", "eE", "Ss", "aa", "GO", "Ye", "ve", "te", "Al"))
    # Fans sometimes stretch one sound for emphasis.
    cheers = (
        ("G", "o", " team!"),
        ("G", "o", "al!"),
        ("Y", "e", "s!"),
        ("N", "o", "!"),
        ("What a s", "a", "ve!"),
        ("Nice pas", "s", "!"),
        ("W", "o", "w!"),
    )
    parts = []
    size = 0
    while size < n:
        head, letter, tail = rng.choice(cheers)
        text = head + letter * rng.choice((1, 1, 1, 2, 3, 5)) + tail + " "
        parts.append(rng.choice((text, text.lower(), text.upper())))
        size += len(text)
    return "".join(parts)[:n], pair


def total(line, pair):
    line = line.lower()
    pair = pair.lower()
    # Only a repeated letter can share a character with its next match.
    if pair[0] != pair[1]:
        return line.count(pair)
    hits = 0
    pos = line.find(pair)
    while pos != -1:
        hits += 1
        pos = line.find(pair, pos + 1)
    return hits


def check(line, pair):
    target = pair.upper()
    return sum(line[i:i + 2].upper() == target for i in range(len(line) - 1))
