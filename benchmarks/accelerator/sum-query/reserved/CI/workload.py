"""Budget headroom across festival power strip hire options."""


SOURCE = "sum(booking[1] * (booking[2] * (booking[3] - rate[1]) - rate[2] - rate[3]) for booking in bookings for rate in tariffs if rate[0] >= booking[0])"


def direct(data):
    bookings = data["bookings"]
    tariffs = data["tariffs"]
    return sum(booking[1] * (booking[2] * (booking[3] - rate[1]) - rate[2] - rate[3]) for booking in bookings for rate in tariffs if rate[0] >= booking[0])


def generate(seed, n):
    # Sample both small stall bookings and larger equipment desks.
    stalls = (2, 3, 3, 4)
    desks = (4, 5, 5, 6, 6, 7, 8, 8)
    quantities = (1, 1, 1, 2, 2, 3, 4, 6)
    durations = (1, 2, 2, 2, 3, 3, 4, 5)
    sizes = (4, 4, 4, 6, 6, 6, 8, 8)
    bookings = []
    tariffs = []
    # Fixed integer recurrence keeps the sampling independent of library versions.
    draw = seed & 0xffffffff
    for i in range(n):
        draw = (1664525 * draw + 1013904223) & 0xffffffff
        needed = desks[draw >> 29] if (i + seed) & 1 else stalls[draw >> 30]
        quantity = quantities[(draw >> 26) & 7]
        days = durations[(draw >> 23) & 7]
        budget = 165 + 35 * needed + 5 * ((draw >> 18) & 31)
        bookings.append((needed, quantity, days, budget))

        draw = (1664525 * draw + 1013904223) & 0xffffffff
        capacity = sizes[draw >> 29]
        daily = 95 + 32 * capacity + 5 * ((draw >> 24) & 31)
        preparation = 10 + 5 * ((draw >> 20) & 15)
        collection = 5 * ((draw >> 16) & 15)
        tariffs.append((capacity, daily, preparation, collection))
    return {"bookings": tuple(bookings), "tariffs": tuple(tariffs)}
