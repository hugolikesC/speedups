"""Measure duet framing error over a puppet theater's preview catalog."""

from random import Random


SOURCE = "sum(layout[2] * lead[3] * guest[2] * (lead[2] + guest[1] - 2 * layout[1]) * (lead[2] + guest[1] - 2 * layout[1]) for lead in leads for layout in layouts if layout[0] == lead[0] for guest in guests if lead[1] != guest[0])"


def direct(data):
    leads = data["leads"]
    layouts = data["layouts"]
    guests = data["guests"]
    return sum(
        layout[2] * lead[3] * guest[2]
        * (lead[2] + guest[1] - 2 * layout[1])
        * (lead[2] + guest[1] - 2 * layout[1])
        for lead in leads
        for layout in layouts if layout[0] == lead[0]
        for guest in guests if lead[1] != guest[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer between 1 and 8192")
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = pick(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    shows = (n + 5) // 6
    # The three inner sockets have twice as many mounting options as the ends.
    mounts = (0, 2, 1, 3, 2, 4, 1, 3)
    first = pick(len(mounts))
    leads, layouts, guests = [], [], []
    for i in range(n):
        # Give each production a small core cast and shot list, then add
        # extra lead variants and shots independently.
        show = i % shows if i < 2 * shows else pick(shows)
        scene = i % shows if i < 2 * shows else pick(shows)
        socket = mounts[pick(len(mounts))]
        anchor = (socket - 2) * 180 + pick(101) - 50
        leads.append((show, socket, anchor, 1 + pick(4)))
        layouts.append((scene, pick(241) - 120, 6 * (1 + pick(12)), i))
        slot = mounts[(first + i) % len(mounts)]
        center = (slot - 2) * 180 + pick(101) - 50
        guests.append((slot, center, 1 + pick(4), i))
    return {
        "leads": shuffled(leads),
        "layouts": shuffled(layouts),
        "guests": shuffled(guests),
    }
