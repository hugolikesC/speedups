"""Count recurring words in a nursery delivery crew's radio transcript.

The size n is the number of words spoken, possibly ending mid-message.
A word is a run of ASCII letters, ignoring case. All other characters
separate words. Each distinct word heard at least three times counts once.
"""

from collections import Counter
from random import Random


_HERBS = ("basil", "mint", "thyme", "dill", "parsley", "sage", "rosemary")
_STARTS = ("East", "West", "North", "South", "Pine", "Ash", "Brook", "Lake")
_ENDS = ("field", "bank", "view", "gate", "ford", "park", "wood", "hill")
_MESSAGES = (
    "{shop} needs more {herb}.",
    "Please load the {herb} for {shop}.",
    "More {herb} for {shop}, please.",
    "Is the {herb} ready for {shop}?",
    "Yes, the {herb} is on the truck for {shop}.",
    "Heading to {shop} now with the {herb}.",
)


def generate(seed, n):
    rng = Random(seed)
    lines = []
    while n > 0:
        shop = rng.choice(_STARTS) + rng.choice(_ENDS)
        herb = rng.choice(_HERBS)
        message = rng.choice(_MESSAGES).format(shop=shop, herb=herb)
        words = message.split()[:n]
        lines.append(" ".join(words))
        n -= len(words)
    return ("\n".join(lines),)


def total(transcript):
    separators = {i: " " for i in range(128) if not chr(i).isalpha()}
    words = transcript.lower().translate(separators).split()
    counts = Counter(words)
    return sum(count >= 3 for count in counts.values())


def check(transcript):
    words = []
    start = 0
    for i, char in enumerate(transcript + " "):
        if "A" <= char <= "Z" or "a" <= char <= "z":
            continue
        if start < i:
            words.append(transcript[start:i].lower())
        start = i + 1
    return sum(words.count(word) >= 3 for word in set(words))
