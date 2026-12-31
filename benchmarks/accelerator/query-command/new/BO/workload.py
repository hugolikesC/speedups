"""Badminton court minutes lost when an earlier session finishes late."""


SOURCE = "sum(block[1] * (finish[3] - gap[2]) for block in bookings for finish in finishes if finish[1] == block[0] for gap in changeovers if gap[2] < finish[3])"


def direct(data):
    bookings = data["bookings"]
    finishes = data["finishes"]
    changeovers = data["changeovers"]
    return sum(block[1] * (finish[3] - gap[2])
               for block in bookings
               for finish in finishes if finish[1] == block[0]
               for gap in changeovers if gap[2] < finish[3])


def generate(seed, n):
    """Sample bookings and recorded finishes by hall, with gaps pooled across halls."""
    state = seed % 2147483646 + 1

    def draw(bound):
        nonlocal state
        state = 48271 * state % 2147483647
        return state * bound // 2147483647

    def shuffled(records):
        for i in range(len(records) - 1, 0, -1):
            j = draw(i + 1)
            records[i], records[j] = records[j], records[i]
        return tuple(records)

    courts = (1, 1, 1, 2, 2, 3, 4, 6)
    lengths = (30, 45, 60, 60, 90, 120)
    # A sample of early, on-time and late finishes, in whole minutes.
    bands = ((6, 10), (-4, -1), (0, 0), (1, 5),
             (11, 25), (-12, -5), (0, 0), (1, 5))
    breaks = (0, 5, 10, 5, 15, 0, 10, 20)
    halls = (n + 31) // 32
    bookings = []
    finishes = []
    changeovers = []
    for i in range(n):
        hall = 1 + i * halls // n
        start = 540 + 15 * draw(45)
        duration = lengths[draw(len(lengths))]
        bookings.append((hall, courts[draw(len(courts))], start, start + duration))

        scheduled = 540 + 15 * draw(49)
        low, high = bands[i % len(bands)]
        offset = low + draw(high - low + 1)
        finishes.append((scheduled, hall, scheduled + offset, offset))

        end = 540 + 15 * draw(49)
        spare = breaks[i % len(breaks)]
        changeovers.append((end, end + spare, spare, i + 1))

    return {
        "bookings": shuffled(bookings),
        "finishes": shuffled(finishes),
        "changeovers": shuffled(changeovers),
    }
