"""Count adjacent pairs of equal words in synthetic stage directions.

Words contain only ASCII letters and are separated by spaces. Capitalization
does not affect equality. Pairs overlap, so "Go go GO" contributes two.
Empty text and a single word both give zero.
"""

import random
from itertools import groupby, pairwise


def generate(seed, n):
    """Join short cues with occasional repeated words and changes of case."""
    rng = random.Random(seed)
    cues = (
        "Open the curtain",
        "Dim the lights",
        "Move the chairs to the left",
        "Wait for the signal",
        "Bring the lights up",
        "Clear the stage",
        "Close the curtain",
    )
    words = []
    while len(words) < n:
        for word in rng.choice(cues).split():
            words.append(word)
            if rng.randrange(8) == 0:
                words.append(rng.choice((word, word.lower(), word.upper())))
                if rng.randrange(6) == 0:
                    words.append(word.capitalize())
    del words[n:]
    return (" ".join(words),)


def total(text):
    return sum(left == right for left, right in pairwise(text.lower().split()))


def check(text):
    """Each run of k equivalent words contributes k minus one pairs."""
    words = text.split()
    runs = sum(1 for _ in groupby(words, key=str.casefold))
    return len(words) - runs
