"""Cost of temporary lighting packs for prospective concert bookings."""

SOURCE = "sum(rack[2] + (show[0] - rack[0]) * (rack[1] * (show[1] + show[2]) + rack[3] * show[3]) for show in shows for rack in racks if rack[0] < show[0])"


def direct(data):
    shows = data["shows"]
    racks = data["racks"]
    return sum(
        rack[2] + (show[0] - rack[0]) * (rack[1] * (show[1] + show[2]) + rack[3] * show[3])
        for show in shows
        for rack in racks if rack[0] < show[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows per table")
    cursor = (seed * 2654435761 + (seed >> 32)) & 4294967295

    def pick(size):
        nonlocal cursor
        cursor = (1664525 * cursor + 1013904223) & 4294967295
        return (cursor * size) >> 32

    # Sample a club, a hall, an arena and a second hall in each block.
    demand = ((2, 3, 3, 4, 4), (5, 6, 6, 7, 8), (9, 10, 12, 12, 16))
    capacity = ((1, 2, 2, 3, 4), (4, 4, 6, 6, 8), (8, 10, 12, 12, 16))
    nights = (1, 1, 1, 2, 2, 3, 4)
    shows = []
    racks = []
    for i in range(n):
        size = (0, 1, 2, 1)[i % 4]
        packs = demand[size][pick(5)]
        shows.append((packs, nights[pick(7)], 1 + pick(size + 1), 6 + pick(15)))

        available = capacity[size][pick(5)]
        racks.append((available, 2000 + 250 * pick(17), 4500 + 500 * pick(32), 60 + 5 * pick(15)))

    for table in (shows, racks):
        for j in range(n - 1, 0, -1):
            k = pick(j + 1)
            table[j], table[k] = table[k], table[j]
    return {"shows": tuple(shows), "racks": tuple(racks)}
