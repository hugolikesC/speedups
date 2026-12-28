"""Export the oldest open ticket in every cell of a support queue status page."""

from random import Random


def project(row):
    """The page has three columns per queue, numbered from zero."""
    return 3 * row[1] + row[2]


def special(rows, requests):
    """Index the first row in each occupied cell of this snapshot."""
    first = {}
    keep = first.setdefault
    for index, (_, queue, stage, _) in enumerate(rows):
        keep(3 * queue + stage, index)
    return tuple(first.get(cell, -1) for cell in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    queues = 16 + draw(9)
    tickets = 768 + draw(385)
    # Build a full page from the configured roster, including the reserve queue.
    page = tuple(3 * q + stage for q in range(1, queues + 1) for stage in range(3))

    def snapshot(intake_only):
        rows = []
        for ticket in range(1, tickets + 1):
            # The general inbox receives extra traffic. The last queue is idle.
            queue = 1 if draw(4) == 0 else 1 + draw(queues - 1)
            if intake_only:
                stage = 0
            else:
                bucket = draw(10)
                stage = 0 if bucket < 2 else 1 if bucket < 5 else 2
            minutes = draw((360, 2880, 10080)[stage])
            rows.append((ticket, queue, stage, minutes))
        rows.sort(key=lambda row: (-row[3], row[0]))
        return tuple(rows), page

    return {"ordinary": snapshot(False), "adverse": snapshot(True)}
