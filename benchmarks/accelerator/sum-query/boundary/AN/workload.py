"""Fabric area for a reference library of neutral roller prints."""


SOURCE = "sum(fabric[1] * (fabric[3] + roller[3] + (fabric[2] + roller[2]) * roller[1]) for fabric in fabrics for roller in rollers if fabric[0] >= roller[0])"


def direct(data):
    fabrics = data["fabrics"]
    rollers = data["rollers"]
    return sum(
        fabric[1] * (fabric[3] + roller[3] + (fabric[2] + roller[2]) * roller[1])
        for fabric in fabrics
        for roller in rollers
        if fabric[0] >= roller[0]
    )


def generate(seed, n):
    """Build independently ordered fabric requests and roller records."""
    state = seed % 2147483646 + 1

    def pick(limit):
        nonlocal state
        state = state * 16807 % 2147483647
        return state % limit

    def shuffled(records):
        for i in range(len(records) - 1, 0, -1):
            j = pick(i + 1)
            records[i], records[j] = records[j], records[i]
        return tuple(records)

    # Lower codes mean darker ink. Most fabrics need dark marks, while
    # the catalogue offers many patterns in the middle of the grey scale.
    limits = (0, 1, 1, 2, 2, 2, 3, 3, 4, 4, 5, 6, 7, 9, 11, 15)
    shades = (0, 2, 3, 4, 5, 6, 6, 7, 7, 7, 8, 8, 9, 9, 10, 11, 12, 14)
    pitches = (40, 50, 60, 75, 80, 100, 120, 150, 200)
    fabrics = []
    rollers = []
    for i in range(n):
        # Each dozen opens with the workshop's charcoal and pale grey
        # references. The other entries come from independent orders.
        position = i % 12
        if position < 2:
            limit = shade = (1, 13)[position]
        else:
            limit = limits[pick(len(limits))]
            shade = shades[pick(len(shades))]
        width = 50 + 5 * pick(21)
        copies = 2 + pick(7)
        leader = 30 + 5 * pick(11)
        fabrics.append((limit, width, copies, leader))
        pitch = pitches[pick(len(pitches))]
        setup = pick(4)
        runout = 25 + 5 * pick(11)
        rollers.append((shade, pitch, setup, runout))

    return {"fabrics": shuffled(fabrics), "rollers": shuffled(rollers)}
