"""Count outermost groups in a balanced string of parentheses.

For example, '(()())()' has two groups at the top level. The empty string
has none. The requested length n is in characters, rounded up to an even
number so that every opening parenthesis can have a matching close.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    remaining = (n + 1) // 2
    depth = 0
    marks = []
    while remaining:
        # Favor closing an open group slightly to vary group lengths
        # without tending toward very deep nesting.
        if depth == 0 or rng.randrange(5) < 2:
            marks.append("(")
            remaining -= 1
            depth += 1
        else:
            marks.append(")")
            depth -= 1
    return ("".join(marks) + ")" * depth,)


def total(text):
    groups = depth = 0
    for mark in text:
        if mark == "(":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                groups += 1
    return groups


def check(text):
    # Each nonempty balanced prefix ends exactly one outermost group.
    return sum(text.count("(", 0, end) == end // 2
               for end in range(2, len(text) + 1, 2))
