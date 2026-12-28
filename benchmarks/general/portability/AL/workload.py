"""Locate each requested room's earliest opening in a shared calendar feed."""

from random import Random


def project(row):
    return row[0]


def special(rows, requests):
    # An earlier opening overwrites any later entry for the same room.
    first = {rows[i][0]: i for i in range(len(rows) - 1, -1, -1)}
    return tuple(first.get(room, -1) for room in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def sample(values, n):
        pool = list(values)
        return [pool.pop(pick(len(pool))) for _ in range(n)]

    rows = []
    buildings = []
    for site in range(1, 17):
        rooms = [100 * site + number for number in range(1, 25)]
        held = rooms.pop(pick(len(rooms)))
        buildings.append((held, rooms))
        for room in rooms:
            # Split twenty half-hour slots into meetings and free gaps.
            count = 3 + pick(2)
            meetings = [1 + pick(3) for _ in range(count)]
            gaps = [0] + [1] * (count - 1) + [0]
            for _ in range(20 - sum(meetings) - sum(gaps)):
                gaps[pick(count + 1)] += 1

            minute = 480
            for gap, busy in zip(gaps, meetings + [0]):
                end = minute + 30 * gap
                if gap:
                    rows.append((room, minute, end))
                minute = end + 30 * busy

    feed = tuple(sorted(rows, key=lambda row: (row[1], row[0])))
    held, rooms = buildings[pick(len(buildings))]
    favorites = [held] + sample(rooms, 5)
    proposals = favorites + [favorites[pick(6)] for _ in range(42)]
    ordinary = tuple(sample(proposals, len(proposals)))

    # A cross-site review includes the same all-day hold and 47 other rooms.
    inventory = [r for closed, available in buildings
                 for r in [closed] + available if r != held]
    review = [held] + sample(inventory, 47)
    adverse = tuple(sample(review, len(review)))
    return {"ordinary": (feed, ordinary), "adverse": (feed, adverse)}
