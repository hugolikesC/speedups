import json
import random


TITLE = "Print spool priority and pickup deadlines"
DESCRIPTION = (
    "Shuffled print jobs run in rush, standard and bulk order, with earlier pickup "
    "minutes and then fewer sheets from the JSON ticket taking priority within each class."
)


def make(n, seed):
    rng = random.Random(seed)
    jobs = []
    for number in range(1, n + 1):
        if jobs and rng.randrange(16) == 0:
            # Another file from the same order has the same print requirements.
            service, _, ticket = jobs[-1]
        else:
            roll = rng.randrange(100)
            service = 0 if roll < 2 else 1 if roll < 92 else 2
            ticket = json.dumps({
                "pickup_minute": rng.randrange(8 * 60, 18 * 60),
                "sheets": rng.randint(1, 99),
            })
        jobs.append((service, number, ticket))
    rng.shuffle(jobs)
    return tuple(jobs)


def primary(row):
    return row[0]


def secondary(row):
    ticket = json.loads(row[2])
    # Each job uses at most 99 sheets, so the last two digits break minute ties.
    return 100 * ticket["pickup_minute"] + ticket["sheets"]


def limit(n):
    return max(1, n // 100)
