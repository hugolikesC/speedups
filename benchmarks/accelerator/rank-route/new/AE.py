from random import Random


TITLE = "Chess puzzle warmups near rating 1600"
DESCRIPTION = (
    "Select up to twelve puzzles closest to a difficulty rating of 1600. "
    "At equal distance prefer puzzles with fewer moves for the solver, "
    "keeping archive order on remaining ties."
)


def make(n, seed):
    rng = Random(seed)
    motifs = ("fork", "pin", "skewer", "deflection", "discovered attack", "back rank")
    archive = []
    for number in range(1, n + 1):
        moves = rng.choice((1, 2, 2, 2, 3, 3, 4, 5))
        rating = rng.randint(900, 1900) + 100 * (moves - 1)
        motif = rng.choice(motifs)
        side = rng.choice(("white", "black"))
        archive.append((f"TAC-{number:05d}", rating, moves, motif, side))
    return tuple(archive)


def primary(row):
    return abs(row[1] - 1600)


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)
