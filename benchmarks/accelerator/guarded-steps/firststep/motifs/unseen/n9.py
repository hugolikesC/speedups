"""Pack cartons in order onto fixed shelves with a two-unit gap and report unused space."""


def solve(data, seed):
    capacity = 80 + seed % 80
    occupied = 0
    shelves = 0
    spare = 0
    for x in data:
        width = 1 + x % 64
        if occupied == 0:
            shelves = 1
            occupied = width
        elif occupied + 2 + width > capacity:
            spare += capacity - occupied
            occupied = width
            shelves += 1
        else:
            occupied += 2 + width
    spare += capacity - occupied if occupied else 0
    return shelves, spare


def control(data, seed):
    # Charge a trailing gap to every carton and extend each shelf by one gap.
    size = 82 + seed % 80
    widths = data.translate(bytes((x & 63) + 3 for x in range(256)))
    room = rows = 0
    for packed in widths:
        if packed > room:
            rows += 1
            room = size
        room -= packed
    return rows, rows * size - sum(widths)
