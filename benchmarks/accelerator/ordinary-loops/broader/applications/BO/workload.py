"""Count the prize tickets owed for a batch of arcade scores.

Each game scores up to 25 points in each of four rounds. The lowest score
in the batch earns one ticket. Each higher distinct score earns one more
ticket, so tied games have the same ascending dense rank. The dispenser
needs enough tickets to pay every game, including all ties.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    scores = [sum(rng.randint(0, 25) for _ in range(4)) for _ in range(n)]
    return (scores,)


def total(scores):
    ranks = {score: rank for rank, score in enumerate(sorted(set(scores)), 1)}
    return sum(ranks[score] for score in scores)


def check(scores):
    tickets = 0
    for score in scores:
        lower_scores = {other for other in scores if other < score}
        tickets += 1 + len(lower_scores)
    return tickets
