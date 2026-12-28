"""Find the oldest waiting support ticket for each desk and language."""

from random import Random


def project(row):
    """The language confirmed by triage takes precedence over detection."""
    return 10 * row[2] + (row[4] or row[3])


def special(rows, requests):
    """Fill a two-digit dispatch table from newest ticket to oldest."""
    heads = [-1] * 100
    for i in range(len(rows) - 1, -1, -1):
        _, _, desk, detected, corrected = rows[i]
        heads[10 * desk + (corrected or detected)] = i
    return tuple(heads[q] if 0 <= q < 100 else -1 for q in requests)


def _snapshot(pick, incident_batches):
    # Each import batch contains related reports from one channel and market.
    rows = []
    minute = 0
    incident_desk = 1 + pick(7)
    incident_language = 1 + pick(6)
    for batch in range(36):
        if batch < incident_batches:
            desk, detected = incident_desk, incident_language
        else:
            desk, detected = 1 + pick(7), 1 + pick(6)
        channel = 1 + pick(3)
        minute += 1 + pick(4)
        for _ in range(18 + pick(19)):
            minute += pick(8) == 0
            corrected = 0
            if pick(25) == 0:
                corrected = 1 + (detected + pick(5)) % 6
            rows.append((minute, channel, desk, detected, corrected))
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    regular = _snapshot(pick, 0)
    # Each language team checks four staffed desks. The shift lead checks
    # the standby desk and repeats the first team's checks at handoff.
    roster = []
    for language in range(1, 7):
        desks = sorted(range(1, 8), key=lambda _: draw())
        roster.extend(10 * desk + language for desk in desks[:4])
    roster.append(81 + pick(6))
    roster.extend(roster[:4])

    backlog = _snapshot(pick, 30)
    # The incident review covers every combination, starting at a rotating desk.
    first = pick(8)
    sweep = tuple(10 * (1 + (first + i) % 8) + language
                  for i in range(8) for language in range(1, 7))
    return {"ordinary": (regular, tuple(roster)), "adverse": (backlog, sweep)}
