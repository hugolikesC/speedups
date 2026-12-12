"""Invented pool standings and handball score displays."""

from itertools import islice
from random import Random


POOLS = "ABCDEFGHIJKL"


def _rounds(size, rng):
    """Pair the two ends of a rotating list, fixing the first team."""
    order = list(range(1, size + 1))
    rng.shuffle(order)
    for _ in range(size - 1):
        yield tuple((order[i], order[-1 - i]) for i in range(size // 2))
        order[1:] = order[-1:] + order[1:-1]


def pool_results(seed):
    """Raw scores, immutable throughout a tournament."""
    rng = Random(f"results/{seed}")
    goals = (0, 0, 1, 1, 1, 2, 2, 3, 4)
    book = []
    for _ in POOLS:
        days = []
        for games in _rounds(8, rng):
            days.append(tuple((i, j, rng.choice(goals), rng.choice(goals))
                              for i, j in games))
        book.append(tuple(days))
    return tuple(book)


def _standings(seed):
    book = pool_results(seed)

    def evaluate(key):
        if (len(key) != 3 or key[1] != "/" or key[0] not in POOLS
                or key[2] not in "1234567"):
            return None
        group = book[POOLS.index(key[0])]
        points, scored, allowed = [0] * 9, [0] * 9, [0] * 9
        for games in group[:int(key[2])]:
            for i, j, a, b in games:
                scored[i] += a
                scored[j] += b
                allowed[i] += b
                allowed[j] += a
                if a == b:
                    points[i] += 1
                    points[j] += 1
                else:
                    points[i if a > b else j] += 3
        order = sorted(range(1, 9), key=lambda i: (
            -points[i], allowed[i] - scored[i], -scored[i], i))
        return "|".join(f"{key[0]}{i} {points[i]} {scored[i] - allowed[i]:+d} {scored[i]}"
                        for i in order)

    # After each round, match reports and club pages independently enqueue
    # a standings panel. Only the group and completed round affect the panel.
    rng = Random(f"pages/{seed}")
    batches = []
    for day in range(1, 8):
        for copies in (4, 8):
            requests = [f"{pool}/{day}" for pool in POOLS for _ in range(copies)]
            rng.shuffle(requests)
            batches.append(requests)
    return "m-pool-standings", evaluate, batches


def _score_line(key):
    """Format a generated score snapshot for an ASCII display."""
    if not 14 <= len(key) <= 16 or not key.isascii():
        return None
    fields = key.split("/")
    if len(fields) != 5:
        return None
    home, away, a, b, phase = fields
    return f"{home} {a:>2}-{b:<2} {away} {phase}".encode("ascii")


def _handball(seed):
    rng = Random(f"courts/{seed}")
    goals = (0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 4)
    batches = []
    for games in islice(_rounds(12, rng), 7):
        scores = [[0, 0] for _ in games]
        # Two 30-minute halves, a six-minute break and a separate clock.
        for minute in range(0, 67, 3):
            if 0 < minute <= 30 or minute > 36:
                for pair in scores:
                    pair[0] += rng.choice(goals)
                    pair[1] += rng.choice(goals)
            if minute < 30:
                phase = "H1"
            elif minute <= 36:
                phase = "HT"
            elif minute < 66:
                phase = "H2"
            else:
                phase = "FT"
            batches.append([f"H{i:02d}/H{j:02d}/{a}/{b}/{phase}"
                            for (i, j), (a, b) in zip(games, scores)])
    return "m-handball-display", _score_line, batches


def cases(seed):
    """Yield two fresh streams in fixed order with independent generators."""
    yield _standings(seed)
    yield _handball(seed)
