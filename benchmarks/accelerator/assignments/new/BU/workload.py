"""Keep a running location total for a repeating warehouse kit route."""

from itertools import pairwise
from random import Random


NAMES = ("last_cm", "total_cm", "picks", "move1", "move2", "move3", "move4", "move5")
SOURCE = (
    "last_cm += move1\n"
    "total_cm += last_cm\n"
    "picks += 1\n"
    "move1, move2, move3, move4, move5 = move2, move3, move4, move5, move1"
)


def generate(seed):
    """Resume a pick log at a previously recorded stop in a single aisle."""
    rng = Random(seed)
    pitch = rng.choice((45, 60, 75, 90))
    a, b, c, d, e = sorted(bay * pitch for bay in rng.sample(range(1, 65), 5))
    route = (a, c, e, d, b)
    picks = rng.randint(1, 160)
    laps, partial = divmod(picks, 5)
    total_cm = laps * sum(route) + sum(route[:partial])
    last_cm = route[partial - 1]
    upcoming = (last_cm,) + route[partial:] + route[:partial]
    moves = tuple(target - start for start, target in pairwise(upcoming))
    return (last_cm, total_cm, picks) + moves


def direct(state, ticks):
    """Record each new location before rotating the five signed moves."""
    last_cm, total_cm, picks, move1, move2, move3, move4, move5 = state
    for _ in range(ticks):
        last_cm += move1
        total_cm += last_cm
        picks += 1
        move1, move2, move3, move4, move5 = move2, move3, move4, move5, move1
    return last_cm, total_cm, picks, move1, move2, move3, move4, move5
