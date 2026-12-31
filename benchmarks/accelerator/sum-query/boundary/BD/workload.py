"""Count the ways to place one kitchen tray in an open rack slot."""

SOURCE = "sum((lot[1] * lot[2] + lot[3]) * (rack[1] * rack[2] - rack[3]) for lot in trays for rack in racks if lot[0] < rack[0])"


def direct(data):
    trays = data["trays"]
    racks = data["racks"]
    return sum((lot[1] * lot[2] + lot[3]) * (rack[1] * rack[2] - rack[3])
               for lot in trays for rack in racks if lot[0] < rack[0])


def generate(seed, n):
    """Sample standard and assorted stock in pairs, with a final singleton if needed."""
    state = seed & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    def widths(standard, assorted):
        for i in range(0, n, 2):
            other = assorted[draw(len(assorted))]
            first, second = (standard, other) if draw(2) else (other, standard)
            yield first
            if i + 1 < n:
                yield second

    trays = []
    for width in widths(325, (265, 265, 325, 400, 400, 400, 530, 530)):
        per_stack = (6, 8, 10)[draw(3)]
        trays.append((width, 1 + draw(6), per_stack, draw(per_stack)))

    racks = []
    for opening in widths(340, (280, 325, 325, 400, 415, 415, 530, 550)):
        levels = 5 + draw(16)
        columns = 1 + draw(3)
        racks.append((opening, levels, columns, draw(levels * columns)))
    return {"trays": tuple(trays), "racks": tuple(racks)}
