"""Portable desk rental freight for deliveries and collections."""

SOURCE = "sum((booking[2] + booking[3]) * (part[1] * part[2] + part[3]) * (leg[2] + leg[3]) for booking in bookings for part in contents if part[0] == booking[0] for leg in routes if leg[0] == booking[1])"


def direct(data):
    bookings = data["bookings"]
    contents = data["contents"]
    routes = data["routes"]
    return sum((booking[2] + booking[3]) * (part[1] * part[2] + part[3]) * (leg[2] + leg[3])
               for booking in bookings
               for part in contents if part[0] == booking[0]
               for leg in routes if leg[0] == booking[1])


def generate(seed, n):
    """Build order lines, packing lists and road itineraries with shared IDs."""
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows per table")

    state = 1 + seed % 2147483646

    def pick(size):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state * size // 2147483647

    def shuffled(rows):
        for end in range(len(rows) - 1, 0, -1):
            pos = pick(end + 1)
            rows[pos], rows[end] = rows[end], rows[pos]
        return tuple(rows)

    designs = max(1, n // 4)
    itineraries = max(1, n // 3)
    contents = []
    routes = []
    for i in range(n):
        rank, design = divmod(i, designs)
        if rank == 0:
            units, grams, wrapping = 1, 3200 + pick(2901), 120 + pick(141)
        elif rank == 1:
            units, grams, wrapping = 1, 350 + pick(551), 0
        else:
            units, grams, wrapping = 1 + pick(4), 30 + pick(171), 5 + pick(31)
        contents.append((design, units, grams, wrapping))

        position, itinerary = divmod(i, itineraries)
        outward = 8 + pick(143)
        collection = outward + pick(11) - 5
        routes.append((itinerary, position, outward, collection))

    # Cover each design and itinerary, then mix in repeat bookings.
    destinations = shuffled([i if i < itineraries else pick(itineraries) for i in range(n)])
    bookings = []
    for i, itinerary in enumerate(destinations):
        design = i if i < designs else pick(designs)
        ordered = 4 + pick(37)
        spares = pick(ordered // 10 + 1)
        bookings.append((design, itinerary, ordered, spares))
    return {"bookings": shuffled(bookings), "contents": shuffled(contents),
            "routes": shuffled(routes)}
