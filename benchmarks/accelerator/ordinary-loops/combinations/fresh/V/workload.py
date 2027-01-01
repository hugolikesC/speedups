"""Count seconds when two display boards show the same label.

The lobby and hall boards start on the first label at second zero. Each
cycles through the same ordered list of distinct labels, holding each for
a fixed number of whole seconds. Changes happen at second boundaries.
The result counts all matching seconds in the first n seconds of operation.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    labels = rng.randint(3, 12)
    lobby_hold, hall_hold = rng.sample(range(4, 21), 2)
    return n, labels, lobby_hold, hall_hold


def total(n, labels, lobby_hold, hall_hold):
    return sum(
        (second // lobby_hold) % labels == (second // hall_hold) % labels
        for second in range(n)
    )


def check(n, labels, lobby_hold, hall_hold):
    lobby = hall = 0
    lobby_left = lobby_hold
    hall_left = hall_hold
    matches = 0
    for _ in range(n):
        if lobby == hall:
            matches += 1
        lobby_left -= 1
        hall_left -= 1
        if lobby_left == 0:
            lobby = (lobby + 1) % labels
            lobby_left = lobby_hold
        if hall_left == 0:
            hall = (hall + 1) % labels
            hall_left = hall_hold
    return matches
