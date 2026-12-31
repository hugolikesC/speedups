"""Alternative assignments for a depot dispatching stacks of reusable totes."""


SOURCE = "sum(24 * (booking[2] - stack[1]) - booking[3] - trip[2] - (trip[1] - stack[0]) * stack[2] for booking in bookings for trip in departures if trip[0] == booking[1] for stack in stacks if trip[1] > stack[0])"


def direct(data):
    bookings = data["bookings"]
    departures = data["departures"]
    stacks = data["stacks"]
    return sum(24 * (booking[2] - stack[1]) - booking[3] - trip[2] - (trip[1] - stack[0]) * stack[2] for booking in bookings for trip in departures if trip[0] == booking[1] for stack in stacks if trip[1] > stack[0])


def generate(seed, n):
    """Make a day's bookings, scheduled departures and cleaned stacks."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 bookings")
    state = seed & 0x7FFFFFFF

    def draw(count):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return state * count >> 31

    routes = (n + 11) // 12
    distance = tuple(5 + draw(41) for _ in range(routes))
    bookings = []
    for number in range(n):
        route = number % routes
        rental = 32 + draw(32) + distance[route] // 4
        collection = 60 + 2 * distance[route] + 5 * draw(12)
        bookings.append((number, route, rental, collection))

    departures = []
    for number in range((n + 3) // 4):
        wave, route = divmod(number, routes)
        cutoff = 480 + 210 * wave + 15 * draw(5)
        freight = 130 + 6 * distance[route] + 10 * draw(8)
        departures.append((route, cutoff, freight, number))

    stacks = []
    for number in range(n):
        # One in five stacks is available from the overnight wash shift.
        release = 420 if number % 5 == 0 else 450 + 15 * draw(39)
        processing = 8 + draw(13)
        holding = 1 + draw(2)
        stacks.append((release, processing, holding, number))

    return {"bookings": tuple(bookings), "departures": tuple(departures),
            "stacks": tuple(stacks)}
