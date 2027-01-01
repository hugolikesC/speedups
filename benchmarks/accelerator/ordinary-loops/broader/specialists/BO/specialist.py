"""Total the arcade tickets by counting games at each score.

A whole group of tied games earns its frequency times its dense rank.
Only the distinct scores need sorting. For small batches a sorted copy
also lets us count each rise in rank directly, without a frequency table.
"""

from collections import Counter
from itertools import pairwise


def total(scores):
    games = len(scores)
    if games < 2:
        return games

    if games <= 32:
        tickets = games
        for position, (lower, higher) in enumerate(pairwise(sorted(scores)), 1):
            if lower != higher:
                # All games after this boundary earn one more ticket.
                tickets += games - position
        return tickets

    counts = Counter(scores)
    return sum(rank * counts[score] for rank, score in enumerate(sorted(counts), 1))
