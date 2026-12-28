"""First waiting ticket per support desk, service tier and response status."""

from random import Random


# First-response targets in minutes. Each desk shows two lanes per tier.
_TARGET = (5, 20, 60, 240, 1440)
_DESKS = 12
_LANES = 10
# Cumulative percentages for three different customer mixes.
_MIX = ((40, 70, 90, 98), (5, 18, 56, 90), (1, 4, 14, 42))


def project(row):
    """Encode the desk, tier and whether the response target has been reached."""
    _, desk, tier, age = row
    return 10 * desk + 2 * tier + (age >= _TARGET[tier])


def special(rows, requests):
    """Build a first-position table for the requested desks in this snapshot."""
    active = [False] * _DESKS
    first = [-1] * (_DESKS * _LANES)
    size = len(first)
    for key in requests:
        if 0 <= key < size:
            active[key // _LANES] = True
    targets = _TARGET
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        desk = row[1]
        if active[desk]:
            tier = row[2]
            first[10 * desk + 2 * tier + (row[3] >= targets[tier])] = i
    return tuple(first[k] if 0 <= k < size else -1 for k in requests)


def _snapshot(tickets, panels):
    # One membership row for every desk that can handle the ticket.
    tickets.sort(key=lambda t: t[0], reverse=True)
    rows = tuple((number, desk, tier, age)
                 for number, (age, tier, desks) in enumerate(tickets, 1)
                 for desk in desks)
    # Each panel shows the due queue first, then tickets still within target.
    requests = tuple(10 * desk + 2 * tier + due
                     for desk in panels for due in (1, 0) for tier in range(5))
    return rows, requests


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def service(primary):
        rank = draw(100)
        return sum(rank >= cutoff for cutoff in _MIX[primary % 3])

    # A shift handover. Two supervisors have one desk in common.
    tickets = []
    for number in range(480):
        pool = list(range(_DESKS))
        count = 1 + (number < 144) + (number < 24)
        desks = tuple(pool.pop(draw(len(pool))) for _ in range(count))
        age = min(draw(720), draw(720))
        tickets.append((age, service(desks[0]), desks))
    base = draw(_DESKS)
    panels = tuple((base + i) % _DESKS for i in (0, 1, 2, 2, 3, 4))
    ordinary = _snapshot(tickets, panels)

    # An incident occupies three desks. Two relief desks take fresh arrivals.
    base = draw(_DESKS)
    core = tuple((base + i) % _DESKS for i in range(3))
    relief = ((base + 3) % _DESKS, (base + 4) % _DESKS)
    tickets = []
    for _ in range(720):
        j = draw(3)
        desks = (core[j], core[(j + 1 + draw(2)) % 3])
        tickets.append((30 + draw(690), service(desks[0]), desks))
    for number in range(48):
        j = draw(2)
        desks = (relief[j], relief[1 - j]) if number < 16 else (relief[j],)
        tickets.append((draw(30), service(desks[0]), desks))
    return {"ordinary": ordinary, "adverse": _snapshot(tickets, relief)}
