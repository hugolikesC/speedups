"""Find the first pending calendar change for each requested room and day."""

from random import Random


REMOVE = 0
PUBLISH = 1


def project(row):
    if row[2] == REMOVE:
        return 100 * row[3] + row[4]
    return 100 * row[5] + row[6]


def special(rows, requests):
    # Reverse writes leave the earliest occurrence at each address.
    first = [-1] * 700
    for i in range(len(rows) - 1, -1, -1):
        r = rows[i]
        if r[2] == REMOVE:
            first[100 * r[3] + r[4]] = i
        else:
            first[100 * r[5] + r[6]] = i
    return tuple(first[k] if 0 <= k < 700 else -1 for k in requests)


def _change(queue, priority, ticket, old, new):
    # A move produces two separate pending actions with the same endpoints.
    detail = old + new
    if old[0] >= 0:
        queue.append((priority, ticket, REMOVE) + detail)
    if new[0] >= 0:
        queue.append((priority, ticket, PUBLISH) + detail)


def _ordered(queue):
    return tuple(sorted(queue, key=lambda r: (-r[0], r[1], r[2])))


def _weekly(pick):
    queue = []
    empty = (-1, -1)
    for ticket in range(336 + pick(64)):
        day, room = pick(5), 1 + pick(48)
        priority = pick(4) + (2 if day == 0 else 0)
        mode = pick(10)
        if mode < 5:
            _change(queue, priority, ticket, empty, (day, room))
        elif mode < 8:
            _change(queue, priority, ticket, (day, room), empty)
        else:
            other = 1 + (room + pick(47)) % 48
            _change(queue, priority, ticket, (day, room), (pick(5), other))

    # Four pinned cells followed by the complete week for one floor.
    base = 1 + 12 * pick(4)
    pins = tuple(100 * pick(5) + base + pick(12) for _ in range(4))
    grid = tuple(100 * day + base + j for day in range(7) for j in range(12))
    return _ordered(queue), pins + grid


def _closure(pick):
    queue = []
    closed = pick(4)
    backup = (closed + 1 + pick(3)) % 4
    ticket = 0
    for day in range(5):
        for j in range(12):
            old = (day, 1 + 12 * closed + j)
            replacement = (day, 1 + 12 * backup + j)
            for _ in range(6 + pick(3)):
                # Relocate the meeting if a replacement is available.
                new = replacement if pick(4) else (-1, -1)
                priority = 4 - day + pick(3)
                _change(queue, priority, ticket, old, new)
                ticket += 1

    # Incident staff inspect two adjacent weekdays across the entire building.
    start = pick(4)
    board = tuple(100 * day + room for day in (start, start + 1)
                  for room in range(1, 49))
    return _ordered(queue), board


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"ordinary": _weekly(pick), "adverse": _closure(pick)}
